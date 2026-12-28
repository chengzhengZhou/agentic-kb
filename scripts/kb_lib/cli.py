"""CLI helpers: Python version, plugin root, UTF-8 stdio, exit codes."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2
EXIT_RESERVED = 3

PYTHON_MIN = (3, 10)


def bootstrap() -> None:
    """Refuse old interpreters and force UTF-8 stdio."""
    if sys.version_info < PYTHON_MIN:
        sys.stderr.write("需要 Python 3.10 以上\n")
        raise SystemExit(EXIT_USAGE)
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


def usage(message: str) -> None:
    sys.stderr.write(message.rstrip() + "\n")
    raise SystemExit(EXIT_USAGE)


def fail(message: str, code: int = EXIT_FAIL) -> None:
    sys.stderr.write(message.rstrip() + "\n")
    raise SystemExit(code)


def plugin_root() -> Path:
    env = os.environ.get("KB_PLUGIN_ROOT", "").strip()
    if env:
        root = Path(env).expanduser().resolve()
        if not (root / "version-policy.json").is_file():
            usage("KB_PLUGIN_ROOT 未指向含 version-policy.json 的目录")
        return root
    here = Path(__file__).resolve()
    for candidate in [here.parent, *here.parents]:
        if (candidate / "version-policy.json").is_file():
            return candidate
    usage("找不到插件根目录（缺少 version-policy.json）")
    raise AssertionError("unreachable")


def load_version_policy() -> dict:
    path = plugin_root() / "version-policy.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        usage(f"无法读取 version-policy.json：{exc}")
        raise AssertionError("unreachable")
    if not isinstance(data, dict):
        usage("version-policy.json 须为对象")
    return data


def emit_json(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")
