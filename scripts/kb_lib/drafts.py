"""Q&A feedback drafts under $KB_HOME/drafts (P1 design, section 4)."""

from __future__ import annotations

import json
import re
import secrets
from datetime import timedelta
from pathlib import Path
from typing import Any

from .ids import ENTRY_TYPES
from .kb_meta import DOMAIN_CODE
from .state import kb_home, load_session, parse_stamp, utc_now, utc_stamp

DRAFT_TTL = timedelta(days=30)
DRAFT_KINDS = {"补充知识", "更正已有条目", "确认待定条目", "决策", "登记知识缺口"}
REFERRING_KINDS = {"更正已有条目", "确认待定条目"}
STATUSES = {"active", "inferred", "disputed", "candidate-deprecated", "deprecated", "superseded", "unknown"}
CONFIDENCE = {"confirmed", "inferred", "low"}
PERSPECTIVES = {"现状", "规划"}


class DraftError(ValueError):
    """A draft payload is invalid."""


def drafts_dir() -> Path:
    return kb_home() / "drafts"


def reminders_enabled() -> bool:
    path = kb_home() / "config.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True
    return not (isinstance(data, dict) and data.get("feedback_reminders") is False)


def set_reminders(enabled: bool) -> None:
    path = kb_home() / "config.json"
    data: dict[str, Any] = {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data = loaded
    except (OSError, json.JSONDecodeError):
        data = {}
    data["feedback_reminders"] = bool(enabled)
    data["updated_at"] = utc_stamp()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def purge_expired() -> list[str]:
    folder = drafts_dir()
    removed: list[str] = []
    if not folder.is_dir():
        return removed
    cutoff = utc_now() - DRAFT_TTL
    for path in sorted(folder.glob("d-*.json")):
        if _created_at(path) < cutoff:
            path.unlink(missing_ok=True)
            removed.append(path.stem)
    return removed


def _created_at(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        stamp = parse_stamp(str(data.get("created_at", "")))
        if stamp is not None:
            return stamp
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    return utc_now()


def has_unexpired_drafts() -> bool:
    folder = drafts_dir()
    if not folder.is_dir():
        return False
    cutoff = utc_now() - DRAFT_TTL
    return any(_created_at(path) >= cutoff for path in folder.glob("d-*.json"))


def add_draft(payload: dict[str, Any], session_id: str | None = None) -> dict[str, Any]:
    _validate(payload)
    purge_expired()
    draft = dict(payload)
    draft["schema"] = 1
    draft["draft_id"] = "d-" + secrets.token_hex(6)
    draft["created_at"] = utc_stamp()
    if session_id:
        draft["session_id"] = session_id
        session = load_session(session_id)
        if session:
            if not draft.get("repository"):
                draft["repository"] = session.get("repository", "")
            if not draft.get("pinned_commit"):
                draft["pinned_commit"] = session.get("pinned_commit", "")
    for key in ("repository", "pinned_commit", "session_id", "project", "context"):
        if not draft.get(key):
            draft[key] = ""
    draft.setdefault("related_ids", [])
    draft.setdefault("evidence", [])
    draft.setdefault("open_questions", [])
    _write(draft)
    return draft


def _validate(payload: dict[str, Any]) -> None:
    if not isinstance(payload, dict):
        raise DraftError("草稿须为对象")
    kind = payload.get("kind")
    if kind not in DRAFT_KINDS:
        raise DraftError(f"kind 取值非法：{kind}")
    if kind == "登记知识缺口":
        if not str(payload.get("question") or "").strip():
            raise DraftError("登记知识缺口需要 question")
    else:
        for name in ("question", "user_words"):
            if not str(payload.get(name) or "").strip():
                raise DraftError(f"缺少字段 {name}")
    related = payload.get("related_ids") or []
    if kind in REFERRING_KINDS and not related:
        raise DraftError(f"{kind} 需要 related_ids")
    entries = payload.get("entries")
    if kind != "登记知识缺口":
        if not isinstance(entries, list) or not entries:
            raise DraftError("entries 不能为空")
        for entry in entries:
            _validate_entry(entry)


def _validate_entry(entry: Any) -> None:
    if not isinstance(entry, dict):
        raise DraftError("条目草稿须为对象")
    if entry.get("type") not in ENTRY_TYPES:
        raise DraftError(f"条目 type 非法：{entry.get('type')}")
    if not isinstance(entry.get("domain"), str) or not DOMAIN_CODE.fullmatch(entry["domain"]):
        raise DraftError(f"条目 domain 非法：{entry.get('domain')}")
    for name in ("title", "conclusion"):
        if not str(entry.get(name) or "").strip():
            raise DraftError(f"条目缺少 {name}")
    if entry.get("status") not in STATUSES:
        raise DraftError(f"条目 status 非法：{entry.get('status')}")
    if entry.get("confidence") not in CONFIDENCE:
        raise DraftError(f"条目 confidence 非法：{entry.get('confidence')}")
    if entry.get("perspective") not in PERSPECTIVES:
        raise DraftError(f"条目 perspective 非法：{entry.get('perspective')}")


def _path(draft_id: str) -> Path:
    if not re.fullmatch(r"d-[0-9a-f]{12}", draft_id):
        raise DraftError("草稿编号格式非法")
    return drafts_dir() / f"{draft_id}.json"


def save_draft(draft: dict[str, Any]) -> None:
    _write(draft)


def _write(draft: dict[str, Any]) -> None:
    path = _path(draft["draft_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def list_drafts(session_id: str | None = None) -> list[dict[str, Any]]:
    purge_expired()
    items: list[dict[str, Any]] = []
    for path in sorted(drafts_dir().glob("d-*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        if session_id and data.get("session_id") != session_id:
            continue
        items.append(
            {
                "draft_id": data.get("draft_id"),
                "created_at": data.get("created_at"),
                "kind": data.get("kind"),
                "question": data.get("question"),
                "session_id": data.get("session_id"),
            }
        )
    return items


def load_draft(draft_id: str) -> dict[str, Any] | None:
    path = _path(draft_id)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def remove_draft(draft_id: str) -> bool:
    path = _path(draft_id)
    if not path.is_file():
        return False
    path.unlink()
    return True


__all__ = [
    "DraftError",
    "add_draft",
    "has_unexpired_drafts",
    "list_drafts",
    "load_draft",
    "purge_expired",
    "reminders_enabled",
    "remove_draft",
    "save_draft",
    "set_reminders",
]
