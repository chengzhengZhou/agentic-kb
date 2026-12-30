"""Host-neutral session hook body. Each host kit calls ``run(<host>)``.

``<host>`` names a directory under ``hosts/``. The hook reads its hint text and
capability flags from that directory, so a kit describes itself. Only the way the
hook is bound and invoked differs between hosts.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

SESSION_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")
NEW_SESSION_SOURCES = {"startup", "clear", "fork"}
KEEP_PIN_SOURCES = {"resume"}
DRAFT_TTL_SECONDS = 30 * 24 * 60 * 60


def plugin_root() -> Path:
    env = os.environ.get("KB_PLUGIN_ROOT", "").strip()
    if env:
        return Path(env)
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        if (parent / "version-policy.json").is_file():
            return parent
    return here.parents[2]


def kb_home() -> Path:
    raw = os.environ.get("KB_HOME", "").strip()
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".kb"


def emit(event: str, context: str) -> None:
    payload = {
        "hookSpecificOutput": {
            "hookEventName": event,
            "additionalContext": context,
        }
    }
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))
    sys.stdout.write("\n")


def persist_plugin_root(root: Path, env_file_var: str | None) -> None:
    """Hosts that hand out an env file get KB_PLUGIN_ROOT appended for later Bash calls."""
    if not env_file_var:
        return
    env_file = os.environ.get(env_file_var, "").strip()
    if not env_file:
        return
    try:
        with open(env_file, "a", encoding="utf-8") as handle:
            handle.write(f"export KB_PLUGIN_ROOT={shlex.quote(str(root))}\n")
    except OSError:
        return


def run_preflight(root: Path) -> tuple[bool, str]:
    script = root / "scripts" / "preflight.py"
    if not script.is_file():
        return False, "找不到运行前检查脚本。修复：确认插件内存在 scripts/preflight.py。"
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--json"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, "运行前检查未能完成。修复：确认 git 与 Python 3.10 以上可用。"
    if proc.returncode == 0:
        return True, ""
    reason, fix = parse_preflight_failure(proc.stdout, proc.stderr)
    text = reason
    if fix:
        text = f"{reason}\n{fix}" if reason else fix
    return False, text or "运行前检查未通过。修复：确认 git 与 Python 3.10 以上可用。"


def parse_preflight_failure(stdout: str, stderr: str) -> tuple[str, str]:
    blob = (stdout or "").strip()
    if blob:
        try:
            data = json.loads(blob)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict):
            reason = str(data.get("reason") or "").strip()
            fix = str(data.get("fix") or "").strip()
            if reason or fix:
                return reason, fix
        return blob, ""
    err = (stderr or "").strip()
    return err, ""


def read_repository_field(path: Path) -> str | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line.startswith("repository:"):
            continue
        value = line[len("repository:") :].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1].strip()
        return value or None
    return None


def find_project_repository(cwd: str) -> tuple[bool, str | None]:
    try:
        current = Path(cwd).resolve()
    except OSError:
        return False, None
    if not current.exists():
        current = Path(cwd)
    for directory in [current, *current.parents]:
        marker = directory / ".kb.yaml"
        if marker.is_file():
            return True, read_repository_field(marker)
    return False, None


def default_repository() -> str | None:
    config = kb_home() / "config.json"
    if not config.is_file():
        return None
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("default_repository")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def is_connected(cwd: str) -> bool:
    found, repository = find_project_repository(cwd)
    if found:
        return bool(repository)
    return default_repository() is not None


def usable_session_id(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    session_id = raw.strip()
    if session_id and SESSION_ID_RE.fullmatch(session_id):
        return session_id
    return None


def session_file(session_id: str) -> Path:
    return kb_home() / "sessions" / f"{session_id}.json"


def note_session_source(source: str, session_id: str | None) -> None:
    """Resume keeps an existing pin. A new session does not read another session's pin.

    The hook does not write session files and does not clone or fetch. Pinning
    happens on the first query. This function only avoids touching those files.
    """
    if session_id is None:
        return
    if source in KEEP_PIN_SOURCES:
        session_file(session_id).is_file()
        return
    if source in NEW_SESSION_SOURCES or source == "compact":
        return


def _strip(text: str) -> str:
    return text[:-1] if text.endswith("\n") else text


def read_hint(root: Path, host: str) -> str:
    path = root / "hosts" / host / "session-hint.txt"
    return _strip(path.read_text(encoding="utf-8"))


def per_turn_enabled(root: Path, host: str) -> bool:
    path = root / "hosts" / host / "capabilities.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return isinstance(data, dict) and data.get("per_turn_hint") is True


def has_draft_reminder() -> bool:
    """Unexpired feedback drafts exist and reminders were not turned off (P1 design 4.5)."""
    home = kb_home()
    config = home / "config.json"
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("feedback_reminders") is False:
            return False
    except (OSError, json.JSONDecodeError):
        pass
    folder = home / "drafts"
    if not folder.is_dir():
        return False
    now = time.time()
    for path in folder.glob("d-*.json"):
        try:
            created_text = str(json.loads(path.read_text(encoding="utf-8")).get("created_at", ""))
            if created_text.endswith("Z"):
                created_text = created_text[:-1] + "+00:00"
            created = datetime.fromisoformat(created_text).timestamp()
        except (OSError, ValueError, json.JSONDecodeError, TypeError):
            try:
                created = path.stat().st_mtime
            except OSError:
                continue
        if now - created < DRAFT_TTL_SECONDS:
            return True
    return False


def handle_session_start(payload: dict, root: Path, host: str, env_file_var: str | None) -> None:
    persist_plugin_root(root, env_file_var)
    ok, failure = run_preflight(root)
    if not ok:
        emit("SessionStart", failure)
        return

    cwd = payload.get("cwd")
    if not isinstance(cwd, str) or not cwd.strip():
        cwd = os.getcwd()
    session_id = usable_session_id(payload.get("session_id"))
    source = payload.get("source")
    if not isinstance(source, str):
        source = ""
    note_session_source(source, session_id)

    lines: list[str] = []
    connected = is_connected(cwd)
    if connected:
        lines.append(read_hint(root, host))
        if has_draft_reminder():
            lines.append("本机有未提交的知识库反馈草稿。")
    if session_id:
        lines.append(f"kb_session_id: {session_id}")
    elif not connected:
        # 详设 5.4：未连接时不注入三行提示，stdout 不得全空。
        lines.append("未取得会话键。当前项目未连接知识库。")
    emit("SessionStart", "\n".join(lines))


def handle_user_prompt(root: Path, host: str) -> None:
    if not per_turn_enabled(root, host):
        return
    path = root / "hosts" / host / "turn-hint.txt"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    hint = _strip(text)
    if hint:
        emit("UserPromptSubmit", hint)


def run(host: str, env_file_var: str | None = None) -> int:
    """Entry point for the hook scripts under ``hosts/<host>/``. Reads the payload from stdin."""
    if sys.version_info < (3, 10):
        emit("SessionStart", "需要 Python 3.10 以上。修复：安装 Python 3.10 或更高版本，并确保 python3 指向它。")
        return 0
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        emit("SessionStart", "会话启动输入无法解析。")
        return 0
    if not isinstance(payload, dict):
        emit("SessionStart", "会话启动输入无法解析。")
        return 0

    root = plugin_root()
    event = payload.get("hook_event_name") or "SessionStart"
    try:
        if event == "UserPromptSubmit":
            handle_user_prompt(root, host)
        else:
            handle_session_start(payload, root, host, env_file_var)
    except Exception:
        # Hook failure must not block the session. SessionStart stdout stays non-empty
        # only when this handler already wrote a result; a late failure writes a short line.
        if event != "UserPromptSubmit":
            emit("SessionStart", "会话启动检查未完成。")
    return 0
