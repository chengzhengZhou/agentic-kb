#!/usr/bin/env python3
"""Read one document-channel source, snapshot it and report version changes."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, EXIT_USAGE, bootstrap, emit_json, fail, usage  # noqa: E402
from kb_lib.source_read import ReadError, SourceNotFound, read_source  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--kb-root")
    parser.add_argument("--source")
    parser.add_argument("--fixture-dir")
    parser.add_argument("--today")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.kb_root:
        usage("缺少 --kb-root")
    if not args.source:
        usage("缺少 --source")
    kb_root = Path(args.kb_root).expanduser()
    if not (kb_root / "KB.yaml").is_file():
        usage("目标路径不是知识仓库根")
    fixture_dir = Path(args.fixture_dir).expanduser() if args.fixture_dir else None
    today = None
    if args.today:
        try:
            today = datetime.strptime(args.today, "%Y-%m-%d").date()
        except ValueError:
            usage("--today 须为 YYYY-MM-DD")

    try:
        result = read_source(kb_root, args.source, fixture_dir, today)
    except SourceNotFound as exc:
        fail(str(exc), EXIT_USAGE)
    except ReadError as exc:
        if args.json:
            emit_json({"ok": False, "reason": exc.reason, "detail": exc.detail, "fix": exc.fix, "source": args.source})
        else:
            sys.stdout.write(f"reason: {exc.reason}\ndetail: {exc.detail}\nfix: {exc.fix}\n")
        return EXIT_FAIL
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"来源或回放数据无法读取：{exc}", EXIT_USAGE)

    if args.json:
        emit_json(result)
    else:
        for key in ("source", "type", "channel", "version", "registered_version", "previous_version", "changed", "read_at", "chars", "lines", "text_path", "diff_path"):
            sys.stdout.write(f"{key}: {result[key]}\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
