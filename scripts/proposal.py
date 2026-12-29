#!/usr/bin/env python3
"""Create, check, scan and submit a proposal branch for a Q&A feedback draft."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, EXIT_USAGE, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.proposal import (
    ProposalError,
    check_work,
    discard_work,
    list_remote,
    new_proposal,
    scan_work,
    submit_proposal,
    withdraw,
)  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("command", choices=["new", "check", "scan", "submit", "list", "withdraw", "clean"])
    parser.add_argument("--draft")
    parser.add_argument("--work")
    parser.add_argument("--repository")
    parser.add_argument("--id")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        return _run(args)
    except ProposalError as exc:
        return _fail(args, exc)
    except DraftError as exc:
        return _fail(args, exc)


def _run(args) -> int:
    if args.command == "new":
        if not args.draft:
            usage("缺少 --draft")
        return _ok(args, new_proposal(args.draft))
    if args.command in {"check", "scan", "submit", "clean"}:
        if not args.work:
            usage("缺少 --work")
        work = Path(args.work).expanduser()
        if args.command == "check":
            result = check_work(work)
            _emit(args, result)
            return EXIT_OK if result["ok"] else EXIT_FAIL
        if args.command == "scan":
            result = scan_work(work)
            _emit(args, result)
            return EXIT_OK if result["ok"] else EXIT_FAIL
        if args.command == "submit":
            return _ok(args, submit_proposal(work, args.yes))
        return _ok(args, {"ok": True, "removed": discard_work(work)})
    if args.command == "list":
        if not args.repository:
            usage("缺少 --repository")
        items = list_remote(args.repository)
        return _ok(args, {"ok": True, "proposals": items})
    if not args.repository or not args.id:
        usage("缺少 --repository 或 --id")
    return _ok(args, withdraw(args.repository, args.id, args.yes))


def _emit(args, payload) -> None:
    if args.json:
        emit_json(payload)
    else:
        for key, value in payload.items():
            if isinstance(value, list):
                value = "\n".join(str(item) for item in value) or "无"
            sys.stdout.write(f"{key}: {value}\n")


def _ok(args, payload) -> int:
    _emit(args, payload)
    return EXIT_OK


def _fail(args, exc) -> int:
    code = EXIT_USAGE if exc.reason == "not_confirmed" else EXIT_FAIL
    payload = {"ok": False, "reason": getattr(exc, "reason", "invalid"), "detail": str(exc), "fix": getattr(exc, "fix", "")}
    if args.json:
        emit_json(payload)
    else:
        sys.stdout.write(f"reason: {payload['reason']}\ndetail: {payload['detail']}\nfix: {payload['fix']}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
