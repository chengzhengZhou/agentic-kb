"""Code-channel checkouts, commit pinning and incremental diffs (P2 design, sections 2 and 3)."""

from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

from .gitops import GitError, run_git
from .kb_meta import MetaError, redact_secrets, validate_repository_url
from .state import _atomic_json, kb_home

MAPS_NAME = "code-sources.json"
CLONE_TIMEOUT_HINT = "仓库较大时首次克隆需要一些时间"
TEXT_HINT_SUFFIXES = (
    ".java",
    ".py",
    ".go",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".kt",
    ".rb",
    ".php",
    ".cs",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".rs",
    ".scala",
    ".swift",
    ".vue",
    ".sql",
    ".xml",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".properties",
    ".gradle",
    ".md",
    ".txt",
    ".proto",
    ".sh",
    ".cfg",
    ".ini",
)


class CodeSourceError(RuntimeError):
    """A code source could not be read. reason maps to the P2 design 3.1 and P1 design 2.5 tables."""

    def __init__(self, reason: str, detail: str = "", fix: str = "") -> None:
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail
        self.fix = fix


def maps_path() -> Path:
    return kb_home() / "maps" / MAPS_NAME


def checkouts_dir() -> Path:
    return kb_home() / "checkouts"


def load_maps() -> dict:
    path = maps_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_maps(data: dict) -> None:
    _atomic_json(maps_path(), data)


def checkout_path(source_id: str) -> Path:
    return checkouts_dir() / source_id


def ensure_checkout(source_id: str, remote: str) -> tuple[Path, str, str]:
    """Return (checkout, head commit, default branch). Clones or fetches a read-only checkout."""
    try:
        validate_repository_url(remote, allow_local_git=True)
    except MetaError as exc:
        raise CodeSourceError("bad_remote", str(exc), "来源的获取位置写仓库地址，不写本机路径") from exc
    path = checkout_path(source_id)
    existing = is_checkout(path)
    try:
        if existing:
            run_git(["remote", "set-url", "origin", remote], cwd=path)
            _run(["fetch", "--quiet", "--prune", "origin"], path, "fetch_failed")
        else:
            shutil.rmtree(path, ignore_errors=True)
            path.parent.mkdir(parents=True, exist_ok=True)
            _run(["clone", "--quiet", "--filter=blob:none", "--", remote, str(path)], path.parent, "clone_failed")
    except GitError as exc:
        raise CodeSourceError("git_failed", redact_secrets(str(exc)), "确认 git 可用后重试") from exc
    branch = default_branch(path)
    head = run_git(["rev-parse", "refs/remotes/origin/" + branch], cwd=path).stdout.strip()
    return path, head, branch


def is_checkout(path: Path) -> bool:
    if not (path / ".git").exists():
        return False
    proc = run_git(["rev-parse", "--is-inside-work-tree"], cwd=path, check=False)
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def default_branch(repo: Path) -> str:
    """The branch the remote treats as default. Falls back to the only remote branch, never to a hard-coded name."""
    proc = run_git(["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], cwd=repo, check=False)
    prefix = "refs/remotes/origin/"
    if proc.returncode == 0 and proc.stdout.strip().startswith(prefix):
        return proc.stdout.strip()[len(prefix) :]
    proc = run_git(["ls-remote", "--symref", "origin", "HEAD"], cwd=repo, check=False)
    for line in proc.stdout.splitlines():
        if line.startswith("ref: refs/heads/"):
            return line[len("ref: refs/heads/") :].strip()
    branches = [
        line.strip()[len(prefix) :]
        for line in run_git(["for-each-ref", "--format=%(refname)", f"refs/remotes/origin/"], cwd=repo).stdout.splitlines()
        if line.strip().startswith(prefix) and not line.strip().endswith("/HEAD")
    ]
    if len(branches) == 1:
        return branches[0]
    raise CodeSourceError(
        "branch_unknown",
        "无法确定仓库的默认分支",
        "仓库远端的 HEAD 没有指向任何分支。确认仓库不是空仓库，或在读取时用 --commit 指定提交",
    )


def checkout_commit(repo: Path, commit: str | None) -> str:
    """Pin the checkout to a commit. Returns the full commit id."""
    target = commit or "refs/remotes/origin/HEAD"
    proc = run_git(["rev-parse", "--verify", f"{target}^{{commit}}"], cwd=repo, check=False)
    if proc.returncode != 0:
        raise CodeSourceError(
            "commit_unknown",
            "提交不存在",
            "确认提交号属于该仓库，或去掉 --commit 读默认分支的最新提交",
        )
    full = proc.stdout.strip()
    _run(["checkout", "--quiet", "--detach", full], repo, "checkout_failed")
    return full


def read_commit(repo: Path, commit: str | None) -> str:
    target = commit or "HEAD"
    proc = run_git(["rev-parse", "--verify", f"{target}^{{commit}}"], cwd=repo, check=False)
    if proc.returncode != 0:
        raise CodeSourceError("commit_unknown", "提交不存在", "确认提交号属于该仓库后重试")
    return proc.stdout.strip()


def list_files(repo: Path, commit: str) -> list[str]:
    try:
        return run_git(["ls-tree", "-r", "--name-only", commit], cwd=repo).stdout.split("\n")
    except GitError as exc:
        raise CodeSourceError("git_failed", redact_secrets(str(exc)), "确认提交号属于该仓库后重试") from exc


def changed_files(repo: Path, old_commit: str, new_commit: str) -> list[dict[str, str]]:
    """Return [{status, path}] for files that differ between two commits."""
    proc = run_git(["diff", "--name-status", f"{old_commit}..{new_commit}"], cwd=repo, check=False)
    if proc.returncode != 0:
        raise CodeSourceError("git_failed", "无法比较两个提交", "确认两次读取使用同一仓库后重试")
    items: list[dict[str, str]] = []
    for line in proc.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].startswith(("R", "C")):
            items.append({"status": parts[0][0], "path": parts[2], "from": parts[1]})
        elif len(parts) == 2:
            items.append({"status": parts[0][0], "path": parts[1]})
    return items


def diff_stat(repo: Path, old_commit: str, new_commit: str) -> str:
    proc = run_git(["diff", "--stat", f"{old_commit}..{new_commit}"], cwd=repo, check=False)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def is_text_path(path: str) -> bool:
    return path.lower().endswith(TEXT_HINT_SUFFIXES)


def update_map(source_id: str, remote: str, commit: str, branch: str, today: date) -> dict:
    maps = load_maps()
    entry = dict(maps.get(source_id) or {})
    entry.update(
        {
            "remote": remote,
            "branch": branch,
            "path": checkout_path(source_id).name,
            "last_commit": commit,
            "last_read": today.isoformat(),
        }
    )
    maps[source_id] = entry
    save_maps(maps)
    return entry


def _run(args: list[str], cwd: Path, reason: str) -> None:
    try:
        proc = run_git(args, cwd=cwd, check=False)
    except GitError as exc:
        raise CodeSourceError("git_failed", redact_secrets(str(exc)), "确认 git 可用后重试") from exc
    if proc.returncode != 0:
        detail = redact_secrets((proc.stderr or proc.stdout or "git 失败").strip()[-300:])
        if reason in {"clone_failed", "fetch_failed"}:
            raise CodeSourceError(
                "source_unreachable",
                detail,
                "确认仓库地址正确，且本机有读取权限。" + CLONE_TIMEOUT_HINT,
            )
        raise CodeSourceError("git_failed", detail, "确认 git 可用后重试")


__all__ = [
    "CodeSourceError",
    "changed_files",
    "checkout_path",
    "checkout_commit",
    "checkouts_dir",
    "default_branch",
    "diff_stat",
    "ensure_checkout",
    "is_checkout",
    "is_text_path",
    "list_files",
    "load_maps",
    "maps_path",
    "read_commit",
    "update_map",
]
