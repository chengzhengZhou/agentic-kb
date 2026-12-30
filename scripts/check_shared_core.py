#!/usr/bin/env python3
"""Forbid host-specific names in the shared core."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, bootstrap, plugin_root  # noqa: E402

SCAN_DIRS = ("commands", "workflows", "skills", "agents", "reference", "templates")
FORBIDDEN = (
    "CLAUDE_PLUGIN_ROOT",
    "claude plugin",
    ".claude-plugin",
    "CODEBUDDY_PLUGIN_ROOT",
    "codebuddy plugin",
    ".codebuddy-plugin",
    "CURSOR_PLUGIN_ROOT",
    ".cursor-plugin",
    "/kb:",
    "/kb-",
)


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    del argv
    root = plugin_root()
    hits: list[str] = []
    for name in SCAN_DIRS:
        folder = root / name
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for needle in FORBIDDEN:
                if needle in text:
                    rel = path.relative_to(root).as_posix()
                    hits.append(f"{rel}: {needle}")
    if hits:
        for item in hits:
            sys.stdout.write(item + "\n")
        return EXIT_FAIL
    sys.stdout.write("ok\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
