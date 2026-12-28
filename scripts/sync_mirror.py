#!/usr/bin/env python3
"""Clone or refresh a read-only knowledge mirror and pin a session commit."""

from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.gitops import (  # noqa: E402
    GitError,
    clone,
    commit_exists,
    fetch_origin,
    resolve_trunk,
    show_file,
)
from kb_lib.kb_meta import MetaError, load_kb_yaml, redact_secrets, validate_repository_url  # noqa: E402
from kb_lib.state import (  # noqa: E402
    ensure_home,
    load_mirror_meta,
    load_session,
    mirror_repo,
    new_cli_session_id,
    parse_stamp,
    purge_expired_sessions,
    repo_key,
    resolve_repository,
    save_mirror_meta,
    save_session,
    utc_now,
    utc_stamp,
    validate_session_id,
)
from kb_lib.yaml_lite import YamlError, load_yaml  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--repository")
    parser.add_argument("--session")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--resolve", action="store_true")
    parser.add_argument("--cwd")
    parser.add_argument("--cat")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    ensure_home()
    purge_expired_sessions()

    modes = sum(bool(x) for x in (args.repository, args.resolve, args.cat))
    if modes != 1:
        usage(
            "用法：sync_mirror.py --repository <url> [--session <id>] [--refresh] [--json]\n"
            "或：sync_mirror.py --resolve --cwd <project> [--session <id>] [--json]\n"
            "或：sync_mirror.py --cat <repo相对路径> --session <id>"
        )

    if args.cat:
        return _cat(args.cat, args.session)

    session_id = args.session
    generated = False
    if session_id:
        try:
            validate_session_id(session_id)
        except MetaError as exc:
            usage(str(exc))
    else:
        session_id = new_cli_session_id()
        generated = True

    existing = None if generated else load_session(session_id)
    if existing and existing.get("pinned_commit") and not args.refresh:
        return _emit(args.json, existing, str(existing.get("mirror_path") or ""))

    source = "explicit"
    repository = args.repository
    if args.resolve:
        if not args.cwd:
            usage("--resolve 需要 --cwd")
        try:
            if existing and existing.get("repository") and not args.refresh:
                repository = str(existing["repository"])
                source = "session"
            else:
                repository, source = resolve_repository(Path(args.cwd).expanduser())
        except MetaError as exc:
            _business_fail(args.json, str(exc))
            return EXIT_FAIL
    if not repository:
        usage("缺少知识仓库地址")
    try:
        validate_repository_url(repository, allow_local_git=True)
    except MetaError as exc:
        if source == "project":
            _business_fail(args.json, str(exc))
            return EXIT_FAIL
        usage(str(exc))

    if existing and existing.get("repository") and existing.get("repository") != repository and not args.refresh:
        repository = str(existing["repository"])
        source = "session"

    try:
        payload = _sync(repository, session_id, refresh=args.refresh, previous=existing)
    except MetaError as exc:
        _business_fail(args.json, redact_secrets(str(exc)))
        return EXIT_FAIL
    except GitError as exc:
        _business_fail(args.json, redact_secrets(str(exc)))
        return EXIT_FAIL
    return _emit(args.json, payload, str(payload.get("mirror_path") or ""))


def _cat(relpath: str, session_id: str | None) -> int:
    if not session_id:
        usage("--cat 必须带 --session")
    try:
        validate_session_id(session_id)
    except MetaError as exc:
        usage(str(exc))
    if relpath.startswith("/") or ".." in Path(relpath).parts:
        usage("路径须为仓库相对路径")
    session = load_session(session_id)
    if not session or not session.get("pinned_commit") or not session.get("repo_key"):
        sys.stderr.write("会话未固定\n")
        return EXIT_FAIL
    repo = mirror_repo(str(session["repo_key"]))
    commit = str(session["pinned_commit"])
    if not repo.is_dir() or not commit_exists(repo, commit):
        sys.stderr.write("路径不可读\n")
        return EXIT_FAIL
    try:
        text = show_file(repo, commit, relpath)
    except GitError:
        sys.stderr.write("路径不可读\n")
        return EXIT_FAIL
    sys.stdout.write(text)
    if text and not text.endswith("\n"):
        sys.stdout.write("\n")
    return EXIT_OK


def _sync(repository: str, session_id: str, refresh: bool, previous: dict | None) -> dict:
    key = repo_key(repository)
    repo = mirror_repo(key)
    meta = load_mirror_meta(key) or {}
    now = utc_now()
    sync_status = "cached"
    offline = False
    last_error = ""

    cloned = False
    if not repo.is_dir():
        try:
            if repo.exists():
                raise GitError("镜像路径不可用")
            clone(repository, repo)
            cloned = True
            sync_status = "cloned"
        except GitError as exc:
            if repo.exists() and not meta.get("trunk_commit"):
                _rmtree(repo)
            if meta.get("trunk_commit") and repo.is_dir():
                offline = True
                last_error = redact_secrets(str(exc))
                sync_status = "offline"
            else:
                raise MetaError("无镜像且克隆失败") from exc

    minutes = _mirror_minutes(repo, meta)
    last_sync = parse_stamp(str(meta.get("last_sync_at") or ""))
    need_fetch = cloned is False and (
        refresh or last_sync is None or now - last_sync > timedelta(minutes=minutes)
    )
    if cloned:
        need_fetch = False

    if need_fetch and repo.is_dir() and not offline:
        try:
            fetch_origin(repo)
            sync_status = "fresh"
        except GitError as exc:
            if meta.get("trunk_commit") or _has_commit(repo):
                offline = True
                last_error = redact_secrets(str(exc))
                sync_status = "offline"
                if refresh and previous and previous.get("pinned_commit"):
                    return _pin_existing(previous, session_id, repository, key, meta, last_error)
            else:
                raise MetaError("拉取失败且没有可固定提交") from exc

    if offline and previous and previous.get("pinned_commit") and refresh:
        return _pin_existing(previous, session_id, repository, key, meta, last_error)

    try:
        trunk_ref, trunk_commit = resolve_trunk(repo)
    except GitError as exc:
        if previous and previous.get("pinned_commit"):
            return _pin_existing(previous, session_id, repository, key, meta, redact_secrets(str(exc)))
        raise MetaError("无法读取主干提交") from exc

    last_sync_at = utc_stamp(now) if (cloned or need_fetch) and not offline else str(
        meta.get("last_sync_at") or utc_stamp(now)
    )
    if offline:
        last_sync_at = str(meta.get("last_sync_at") or "")
        trunk_commit = str(meta.get("trunk_commit") or trunk_commit)

    mirror_payload = {
        "schema": 1,
        "repository": repository,
        "repo_key": key,
        "trunk_ref": trunk_ref,
        "trunk_commit": trunk_commit,
        "last_sync_at": last_sync_at or str(meta.get("last_sync_at") or ""),
        "last_sync_ok": not offline,
        "last_error": last_error,
    }
    save_mirror_meta(key, mirror_payload)

    pinned = trunk_commit
    session_payload = {
        "schema": 1,
        "session_id": session_id,
        "repository": repository,
        "repo_key": key,
        "pinned_commit": pinned,
        "pinned_at": utc_stamp(now),
        "sync_status": sync_status,
        "last_sync_at": mirror_payload["last_sync_at"],
        "offline": offline,
        "mirror_path": str(repo),
    }
    save_session(session_payload)
    return session_payload


def _pin_existing(previous: dict, session_id: str, repository: str, key: str, meta: dict, last_error: str) -> dict:
    pinned = str(previous["pinned_commit"])
    mirror_payload = {
        "schema": 1,
        "repository": repository,
        "repo_key": key,
        "trunk_ref": str(meta.get("trunk_ref") or "main"),
        "trunk_commit": str(meta.get("trunk_commit") or pinned),
        "last_sync_at": str(meta.get("last_sync_at") or previous.get("last_sync_at") or ""),
        "last_sync_ok": False,
        "last_error": last_error,
    }
    save_mirror_meta(key, mirror_payload)
    session_payload = dict(previous)
    session_payload.update(
        {
            "schema": 1,
            "session_id": session_id,
            "repository": repository,
            "repo_key": key,
            "pinned_commit": pinned,
            "sync_status": "offline",
            "offline": True,
            "last_sync_at": mirror_payload["last_sync_at"],
            "mirror_path": str(mirror_repo(key)),
        }
    )
    save_session(session_payload)
    return session_payload


def _has_commit(repo: Path) -> bool:
    try:
        resolve_trunk(repo)
        return True
    except GitError:
        return False


def _mirror_minutes(repo: Path, meta: dict) -> int:
    commit = str(meta.get("trunk_commit") or "")
    text = ""
    if commit and repo.is_dir():
        try:
            text = show_file(repo, commit, "KB.yaml")
        except GitError:
            text = ""
    if not text:
        path = repo / "KB.yaml"
        if path.is_file():
            text = path.read_text(encoding="utf-8")
    if not text:
        return 15
    try:
        data = load_yaml(text)
        if isinstance(data, dict):
            value = data.get("mirror_sync_minutes", 15)
            if isinstance(value, int) and value >= 1:
                return value
    except YamlError:
        return 15
    try:
        # Fall back to a full metadata read when the working tree is a KB.
        loaded = load_kb_yaml(repo)
        return int(loaded.get("mirror_sync_minutes", 15))
    except MetaError:
        return 15


def _emit(as_json: bool, payload: dict, mirror_path: str) -> int:
    out = {
        "repository": payload.get("repository", ""),
        "mirror_path": mirror_path or payload.get("mirror_path", ""),
        "pinned_commit": payload.get("pinned_commit", ""),
        "last_sync_at": payload.get("last_sync_at", ""),
        "sync_status": payload.get("sync_status", ""),
        "session_id": payload.get("session_id", ""),
    }
    if as_json:
        emit_json(out)
    else:
        for key, value in out.items():
            sys.stdout.write(f"{key}: {value}\n")
    return EXIT_OK


def _rmtree(path: Path) -> None:
    import shutil

    shutil.rmtree(path, ignore_errors=True)


def _business_fail(as_json: bool, reason: str) -> None:
    if as_json:
        emit_json({"ok": False, "reason": reason})
    else:
        sys.stderr.write(reason + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
