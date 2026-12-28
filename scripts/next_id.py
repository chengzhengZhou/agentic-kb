#!/usr/bin/env python3
"""Allocate the next entry id for a type and domain. Does not write files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.entries import knowledge_markdown, parse_entries_from_text, relpath  # noqa: E402
from kb_lib.ids import ENTRY_TYPES, format_id, parse_id  # noqa: E402
from kb_lib.kb_meta import DOMAIN_CODE, MetaError, domain_codes, load_kb_yaml  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--kb-root")
    parser.add_argument("--type")
    parser.add_argument("--domain")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.kb_root or not args.type or not args.domain:
        usage("用法：next_id.py --kb-root <path> --type <TYPE> --domain <CODE> [--json]")
    if args.type not in ENTRY_TYPES or not DOMAIN_CODE.fullmatch(args.domain):
        usage("类型或领域非法")

    kb_root = Path(args.kb_root).expanduser()
    if not kb_root.is_dir():
        sys.stderr.write("知识库无法解析\n")
        return EXIT_FAIL
    try:
        meta = load_kb_yaml(kb_root)
    except MetaError as exc:
        sys.stderr.write(f"知识库无法解析：{exc}\n")
        return EXIT_FAIL
    if args.domain not in domain_codes(meta):
        usage("类型或领域非法")

    used = 0
    for path in knowledge_markdown(kb_root):
        text = path.read_text(encoding="utf-8")
        for entry in parse_entries_from_text(text, relpath(kb_root, path)):
            parsed = parse_id(entry.entry_id)
            if not parsed:
                continue
            kind, domain, number = parsed
            if kind == args.type and domain == args.domain and number > used:
                used = number
    next_id = format_id(args.type, args.domain, used + 1)
    if args.json:
        emit_json({"id": next_id})
    else:
        sys.stdout.write(next_id + "\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
