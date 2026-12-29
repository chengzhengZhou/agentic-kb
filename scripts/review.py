#!/usr/bin/env python3
"""List, check and apply proposals for review. Writes files in the working copy only; never commits or pushes."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, EXIT_USAGE, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.gitops import GitError  # noqa: E402
from kb_lib.kb_meta import MetaError  # noqa: E402
from kb_lib.review import ReviewError, apply_proposal, check_proposal, list_pending  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("command", choices=["list", "check", "apply"])
    parser.add_argument("--work", help="主维护者的知识仓库工作副本")
    parser.add_argument("--proposal", help="提案编号")
    parser.add_argument("--decision", help="采纳、修改后采纳、退回或驳回")
    parser.add_argument("--reviewer", help="审核人，默认取本机 git 提交人")
    parser.add_argument("--note", default="", help="修改说明，退回时写明要补充什么")
    parser.add_argument("--confidence", help="落地条目的置信度，confirmed 或 inferred；不给则沿用草稿")
    parser.add_argument("--date", help="审核日期，YYYY-MM-DD，默认今天")
    parser.add_argument("--yes", action="store_true", help="apply 必须带，表示决定由主维护者给出")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.work:
        usage("缺少 --work")
    work = Path(args.work).expanduser()
    today = None
    if args.date:
        try:
            today = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            usage("--date 须为 YYYY-MM-DD")
    try:
        if args.command == "list":
            return _ok(args, list_pending(work))
        if not args.proposal:
            usage("缺少 --proposal")
        if args.command == "check":
            result = check_proposal(work, args.proposal)
            _emit(args, result)
            return EXIT_OK if result["ok"] else EXIT_FAIL
        if not args.decision:
            usage("缺少 --decision")
        if not args.yes:
            usage("apply 须带 --yes，表示决定由主维护者给出")
        return _ok(args, apply_proposal(work, args.proposal, args.decision, args.reviewer, args.note, args.confidence, today))
    except ReviewError as exc:
        return _fail(args, exc)
    except (GitError, MetaError) as exc:
        return _fail(args, exc)


def _emit(args, payload) -> None:
    if args.json:
        emit_json(payload)
        return
    for key, value in payload.items():
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False)
        sys.stdout.write(f"{key}: {value}\n")


def _ok(args, payload) -> int:
    _emit(args, payload)
    return EXIT_OK


def _fail(args, exc) -> int:
    code = EXIT_USAGE if getattr(exc, "reason", "") in {"bad_decision", "bad_confidence", "bad_id"} else EXIT_FAIL
    payload = {"ok": False, "reason": getattr(exc, "reason", "git_failed"), "detail": str(exc), "fix": getattr(exc, "fix", "")}
    if args.json:
        emit_json(payload)
    else:
        sys.stdout.write(f"reason: {payload['reason']}\ndetail: {payload['detail']}\nfix: {payload['fix']}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
