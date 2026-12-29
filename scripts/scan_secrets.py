#!/usr/bin/env python3
"""Scan a proposal file for credentials, credentialed URLs and local paths."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, EXIT_USAGE, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.secrets import scan_text  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.file:
        usage("缺少 --file")
    path = Path(args.file).expanduser()
    if not path.is_file():
        usage("文件不存在")
    hits = scan_text(path.read_text(encoding="utf-8"))
    if args.json:
        emit_json({"hits": [{"line": line, "kind": kind, "excerpt": excerpt} for line, kind, excerpt in hits]})
    else:
        for line, kind, excerpt in hits:
            sys.stdout.write(f"{line}\t{kind}\t{excerpt}\n")
    return EXIT_FAIL if hits else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
