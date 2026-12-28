#!/usr/bin/env python3
"""Check Git and Python before any knowledge-base command."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, bootstrap, emit_json  # noqa: E402
from kb_lib.gitops import git_available  # noqa: E402


def main(argv: list[str] | None = None, quiet: bool = False) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--need-lark", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    reason = ""
    fix = ""
    if not git_available():
        reason = "未检测到可用的 Git"
        fix = "安装 Git 并确认 git --version 可以运行"
    elif sys.version_info < (3, 10):
        reason = "Python 版本低于 3.10"
        fix = "安装 Python 3.10 或更高版本，并用 python3 运行"
    else:
        python = shutil.which("python3")
        if not python:
            reason = "未检测到 python3"
            fix = "安装 Python 3.10 或更高版本，并确认 python3 在 PATH 中"
        else:
            try:
                proc = subprocess.run(
                    [python, "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"],
                    capture_output=True,
                    text=True,
                )
            except OSError:
                proc = None
            if proc is None or proc.returncode != 0:
                reason = "python3 版本低于 3.10"
                fix = "安装 Python 3.10 或更高版本"
    if not reason and args.need_lark:
        lark = shutil.which("lark-cli")
        if not lark:
            reason = "未检测到 lark-cli"
            fix = "安装并登录 lark-cli 后再使用飞书通道"
        else:
            try:
                proc = subprocess.run(
                    [lark, "--version"],
                    capture_output=True,
                    text=True,
                )
            except OSError:
                proc = None
            if proc is None or proc.returncode != 0:
                reason = "lark-cli 无法运行"
                fix = "重新安装 lark-cli 并确认已登录"

    if reason:
        if quiet:
            return EXIT_FAIL
        if args.json:
            emit_json({"ok": False, "reason": reason, "fix": fix})
        else:
            sys.stdout.write(f"reason: {reason}\nfix: {fix}\n")
        return EXIT_FAIL
    if quiet:
        return EXIT_OK
    if args.json:
        emit_json({"ok": True, "reason": "", "fix": ""})
    else:
        sys.stdout.write("ok\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
