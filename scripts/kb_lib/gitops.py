"""Git helpers. Never commit, push, or rewrite a user's working copy."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .kb_meta import redact_secrets


class GitError(RuntimeError):
    """A git command failed."""


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_ASKPASS"] = "echo"
    env["GCM_INTERACTIVE"] = "never"
    return env


def run_git(args: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd) if cwd else None,
            env=_env(),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
        )
    except FileNotFoundError as exc:
        raise GitError("未找到 git") from exc
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "git 失败").strip()
        raise GitError(redact_secrets(detail.splitlines()[-1] if detail else "git 失败"))
    return proc


def git_available() -> bool:
    try:
        proc = run_git(["--version"], check=False)
    except GitError:
        return False
    return proc.returncode == 0


def is_git_repo(path: Path) -> bool:
    proc = run_git(["rev-parse", "--is-inside-work-tree"], cwd=path, check=False)
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def init_main(path: Path) -> None:
    run_git(["init", "-b", "main"], cwd=path)


def clone(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    run_git(["clone", "--", url, str(dest)])


def fetch_origin(repo: Path) -> None:
    run_git(["fetch", "origin"], cwd=repo)


def resolve_trunk(repo: Path) -> tuple[str, str]:
    """Return (trunk_ref, commit). trunk_ref is a branch name such as main."""
    head = run_git(["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], cwd=repo, check=False)
    branch = ""
    if head.returncode == 0:
        ref = head.stdout.strip()
        prefix = "refs/remotes/origin/"
        if ref.startswith(prefix):
            branch = ref[len(prefix) :]
    if not branch:
        for candidate in ("main", "master"):
            probe = run_git(
                ["rev-parse", "--verify", f"refs/remotes/origin/{candidate}"],
                cwd=repo,
                check=False,
            )
            if probe.returncode == 0:
                branch = candidate
                break
    if not branch:
        # Fresh clone with a local branch and no remote-tracking HEAD.
        for candidate in ("main", "master"):
            probe = run_git(["rev-parse", "--verify", candidate], cwd=repo, check=False)
            if probe.returncode == 0:
                commit = run_git(["rev-parse", candidate], cwd=repo).stdout.strip()
                return candidate, commit
        raise GitError("无法确定主干分支")
    remote_ref = f"refs/remotes/origin/{branch}"
    probe = run_git(["rev-parse", "--verify", remote_ref], cwd=repo, check=False)
    if probe.returncode == 0:
        return branch, probe.stdout.strip()
    local = run_git(["rev-parse", "--verify", branch], cwd=repo, check=False)
    if local.returncode == 0:
        return branch, local.stdout.strip()
    raise GitError("无法读取主干提交")


def show_file(repo: Path, commit: str, relpath: str) -> str:
    proc = run_git(["show", f"{commit}:{relpath}"], cwd=repo, check=False)
    if proc.returncode != 0:
        raise GitError("路径不可读")
    return proc.stdout


def list_files(repo: Path, commit: str, prefix: str = "") -> list[str]:
    proc = run_git(["ls-tree", "-r", "--name-only", commit], cwd=repo)
    files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if prefix:
        files = [item for item in files if item == prefix or item.startswith(prefix.rstrip("/") + "/")]
    return files


def commit_exists(repo: Path, commit: str) -> bool:
    proc = run_git(["rev-parse", "--verify", f"{commit}^{{commit}}"], cwd=repo, check=False)
    return proc.returncode == 0
