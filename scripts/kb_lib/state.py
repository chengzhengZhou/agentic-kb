"""Local plugin state under $KB_HOME. Never stored in a repository."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .kb_meta import MetaError, find_project_registration, validate_repository_url

SESSION_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")
SESSION_TTL = timedelta(days=7)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_stamp(moment: datetime | None = None) -> str:
    value = moment or utc_now()
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_stamp(value: str) -> datetime | None:
    if not value:
        return None
    try:
        if value.endswith("Z"):
            return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def kb_home() -> Path:
    raw = os.environ.get("KB_HOME", "").strip()
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".kb"


def ensure_home() -> Path:
    root = kb_home()
    for name in ("mirrors", "sessions", "drafts", "work", "maps"):
        (root / name).mkdir(parents=True, exist_ok=True)
    return root


def normalize_repository(url: str) -> str:
    value = url.strip()
    while value.endswith("/"):
        value = value[:-1]
    if value.endswith(".git"):
        value = value[:-4]
        while value.endswith("/"):
            value = value[:-1]
    if value.startswith("git@") and ":" in value:
        userhost, path = value.split(":", 1)
        if "@" in userhost:
            user, host = userhost.split("@", 1)
            return f"{user}@{host.lower()}:{path}"
        return value
    parsed = urlparse(value)
    if parsed.scheme and parsed.hostname:
        host = parsed.hostname.lower()
        netloc = host
        if parsed.port:
            netloc = f"{host}:{parsed.port}"
        if parsed.username:
            auth = parsed.username
            if parsed.password:
                auth += f":{parsed.password}"
            netloc = f"{auth}@{netloc}"
        return parsed._replace(netloc=netloc).geturl()
    return value


def repo_key(url: str) -> str:
    normalized = normalize_repository(url)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def config_path() -> Path:
    return kb_home() / "config.json"


def load_config() -> dict[str, Any]:
    path = config_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_default_repository(url: str) -> dict[str, Any]:
    validate_repository_url(url, allow_local_git=True)
    ensure_home()
    payload = {
        "schema": 1,
        "default_repository": url.strip(),
        "updated_at": utc_stamp(),
    }
    _atomic_json(config_path(), payload)
    return payload


def mirror_dir(key: str) -> Path:
    return kb_home() / "mirrors" / key


def mirror_repo(key: str) -> Path:
    return mirror_dir(key) / "repo"


def mirror_meta_path(key: str) -> Path:
    return mirror_dir(key) / "mirror.json"


def load_mirror_meta(key: str) -> dict[str, Any] | None:
    path = mirror_meta_path(key)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def save_mirror_meta(key: str, payload: dict[str, Any]) -> None:
    ensure_home()
    mirror_dir(key).mkdir(parents=True, exist_ok=True)
    _atomic_json(mirror_meta_path(key), payload)


def session_path(session_id: str) -> Path:
    return kb_home() / "sessions" / f"{session_id}.json"


def validate_session_id(session_id: str) -> str:
    if not session_id or not SESSION_ID_RE.fullmatch(session_id):
        raise MetaError("session_id 只含 [A-Za-z0-9._-]")
    return session_id


def new_cli_session_id() -> str:
    return "cli-" + secrets.token_hex(16)


def load_session(session_id: str) -> dict[str, Any] | None:
    path = session_path(session_id)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def save_session(payload: dict[str, Any]) -> None:
    ensure_home()
    session_id = validate_session_id(str(payload["session_id"]))
    _atomic_json(session_path(session_id), payload)


def purge_expired_sessions() -> None:
    folder = kb_home() / "sessions"
    if not folder.is_dir():
        return
    cutoff = utc_now() - SESSION_TTL
    for path in folder.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        stamp = None
        if isinstance(data, dict):
            stamp = parse_stamp(str(data.get("pinned_at") or data.get("last_sync_at") or ""))
        if stamp is None:
            stamp = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        if stamp < cutoff:
            try:
                path.unlink()
            except OSError:
                pass


def resolve_repository(cwd: Path | None) -> tuple[str, str]:
    """Return (repository, source) where source is project or default."""
    if cwd is not None:
        found = find_project_registration(cwd)
        if found is not None:
            _root, data = found
            return str(data["repository"]).strip(), "project"
    config = load_config()
    default = config.get("default_repository")
    if isinstance(default, str) and default.strip():
        validate_repository_url(default.strip(), allow_local_git=True)
        return default.strip(), "default"
    raise MetaError("未连接知识库")


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
