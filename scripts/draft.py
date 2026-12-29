#!/usr/bin/env python3
"""Manage local Q&A feedback drafts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, EXIT_USAGE, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.drafts import (
    DraftError,
    add_draft,
    list_drafts,
    load_draft,
    purge_expired,
    reminders_enabled,
    remove_draft,
    set_reminders,
)  # noqa: E402
from kb_lib.state import validate_session_id  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("command", choices=["add", "list", "show", "remove", "status", "disable", "enable", "purge"])
    parser.add_argument("--in", dest="source")
    parser.add_argument("--session")
    parser.add_argument("draft_id", nargs="?")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.session:
        try:
            validate_session_id(args.session)
        except ValueError as exc:
            usage(str(exc))
    try:
        return _run(args)
    except DraftError as exc:
        if args.json:
            emit_json({"ok": False, "reason": str(exc)})
        else:
            sys.stderr.write(f"{exc}\n")
        return EXIT_USAGE


def _run(args) -> int:
    want_json = args.json
    if args.command == "add":
        if args.source:
            try:
                payload = json.loads(Path(args.source).expanduser().read_text(encoding="utf-8"))
            except OSError as exc:
                usage(f"草稿文件无法读取：{exc}")
        else:
            payload = json.loads(sys.stdin.read())
        try:
            draft = add_draft(payload, args.session)
        except json.JSONDecodeError as exc:
            usage(f"草稿 JSON 无法解析：{exc}")
        _emit(want_json, draft, lambda: "\n".join(f"{k}: {v}" for k, v in draft.items()))
        return EXIT_OK
    if args.command == "list":
        items = list_drafts(args.session)
        _emit(want_json, {"drafts": items}, lambda: "\n".join(f"{i['draft_id']}\t{i['created_at']}\t{i['kind']}\t{i['question']}" for i in items))
        return EXIT_OK
    if args.command == "show":
        draft = load_draft(args.draft_id or "")
        if draft is None:
            _emit(want_json, {"ok": False, "reason": "草稿不存在"}, lambda: "草稿不存在")
            return EXIT_FAIL
        _emit(want_json, draft, lambda: json.dumps(draft, ensure_ascii=False, indent=2))
        return EXIT_OK
    if args.command == "remove":
        ok = remove_draft(args.draft_id or "")
        _emit(want_json, {"ok": ok}, lambda: "已删除" if ok else "草稿不存在")
        return EXIT_OK if ok else EXIT_FAIL
    if args.command == "status":
        items = list_drafts()
        payload = {"reminders": reminders_enabled(), "drafts": len(items)}
        _emit(want_json, payload, lambda: f"reminders: {payload['reminders']}\ndrafts: {payload['drafts']}")
        return EXIT_OK
    if args.command in {"disable", "enable"}:
        set_reminders(args.command == "enable")
        payload = {"ok": True, "feedback_reminders": args.command == "enable"}
        _emit(want_json, payload, lambda: f"feedback_reminders: {payload['feedback_reminders']}")
        return EXIT_OK
    removed = purge_expired()
    _emit(want_json, {"ok": True, "removed": removed}, lambda: "\n".join(removed) or "无")
    return EXIT_OK


def _emit(want_json: bool, payload, plain) -> None:
    if want_json:
        emit_json(payload)
    else:
        sys.stdout.write(plain() + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
