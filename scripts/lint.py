#!/usr/bin/env python3
"""Lint a knowledge repository."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, EXIT_RESERVED, EXIT_USAGE, bootstrap, usage  # noqa: E402
from kb_lib.kb_meta import MetaError  # noqa: E402
from kb_lib.lint_kb import run_kb_lint  # noqa: E402
from kb_lib.lint_proposal import run_proposal_lint  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--kb-root")
    parser.add_argument("--mode", default="kb", choices=["kb", "proposal"])
    parser.add_argument("--stale-days", type=int)
    parser.add_argument("--today")
    args = parser.parse_args(argv)

    if not args.kb_root:
        usage("缺少 --kb-root")
    kb_root = Path(args.kb_root).expanduser()
    if not kb_root.is_dir():
        usage("根目录不存在")

    if args.mode == "proposal":
        sys.stderr.write("proposal mode is reserved for P1\n")
        run_proposal_lint(kb_root)
        return EXIT_RESERVED

    today = None
    if args.today:
        try:
            today = datetime.strptime(args.today, "%Y-%m-%d").date()
        except ValueError:
            usage("--today 须为 YYYY-MM-DD")
    if args.stale_days is not None and args.stale_days < 1:
        usage("--stale-days 须 >= 1")

    try:
        findings, fail_count = run_kb_lint(kb_root, stale_days=args.stale_days, today=today)
    except MetaError as exc:
        usage(f"KB.yaml 无法解析：{exc}")
        return EXIT_USAGE

    warn_count = 0
    for item in findings:
        sys.stdout.write(item.render() + "\n")
        if item.level == "WARN":
            warn_count += 1
    sys.stdout.write(f"FAIL {fail_count} WARN {warn_count}\n")
    return EXIT_FAIL if fail_count else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
