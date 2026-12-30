#!/usr/bin/env python3
"""Cursor session hook: translates Cursor hook I/O to the shared hook body.

Cursor sessionStart uses camelCase events, conversation_id / workspace_roots,
and replies with additional_context plus env. The shared body still speaks the
Claude-style SessionStart payload, so this file only translates.
"""

from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from kb_lib.session_hook import plugin_root, run  # noqa: E402

HOST = "cursor"
EVENT_MAP = {
    "sessionStart": "SessionStart",
    "SessionStart": "SessionStart",
    "beforeSubmitPrompt": "UserPromptSubmit",
    "UserPromptSubmit": "UserPromptSubmit",
}


def _cwd(payload: dict) -> str:
    raw = payload.get("cwd")
    if isinstance(raw, str) and raw.strip():
        return raw
    roots = payload.get("workspace_roots")
    if isinstance(roots, list):
        for item in roots:
            if isinstance(item, str) and item.strip():
                return item
    env = os.environ.get("CURSOR_PROJECT_DIR", "").strip()
    if env:
        return env
    return os.getcwd()


def _session_id(payload: dict) -> str | None:
    for key in ("session_id", "conversation_id"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def translate_in(payload: dict) -> dict:
    event = payload.get("hook_event_name")
    mapped = EVENT_MAP.get(event, "SessionStart") if isinstance(event, str) else "SessionStart"
    source = payload.get("source")
    if not isinstance(source, str) or not source.strip():
        source = "startup"
    translated = {
        "session_id": _session_id(payload),
        "cwd": _cwd(payload),
        "hook_event_name": mapped,
        "source": source,
    }
    return translated


def _context_from_shared(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        return ""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return text
    if not isinstance(data, dict):
        return text
    nested = data.get("hookSpecificOutput")
    if isinstance(nested, dict):
        value = nested.get("additionalContext")
        if isinstance(value, str):
            return value
    value = data.get("additional_context")
    if isinstance(value, str):
        return value
    value = data.get("additionalContext")
    if isinstance(value, str):
        return value
    return ""


def translate_out(raw: str, event: str) -> dict:
    context = _context_from_shared(raw)
    if event == "UserPromptSubmit":
        payload = {"continue": True}
        if context:
            payload["additional_context"] = context
        return payload
    if not context:
        context = "会话启动检查未完成。"
    return {
        "env": {"KB_PLUGIN_ROOT": str(plugin_root())},
        "additional_context": context,
    }


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.stdout.write(
            json.dumps(
                {"additional_context": "会话启动输入无法解析。"},
                ensure_ascii=False,
            )
        )
        sys.stdout.write("\n")
        return 0
    if not isinstance(payload, dict):
        sys.stdout.write(
            json.dumps(
                {"additional_context": "会话启动输入无法解析。"},
                ensure_ascii=False,
            )
        )
        sys.stdout.write("\n")
        return 0

    translated = translate_in(payload)
    captured = io.StringIO()
    old_in, old_out = sys.stdin, sys.stdout
    sys.stdin = io.StringIO(json.dumps(translated, ensure_ascii=False))
    sys.stdout = captured
    try:
        run(HOST)
    finally:
        sys.stdin = old_in
        sys.stdout = old_out
    out = translate_out(captured.getvalue(), translated["hook_event_name"])
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
