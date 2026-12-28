#!/usr/bin/env python3
"""Create a knowledge repository from templates/kb/."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import (  # noqa: E402
    EXIT_FAIL,
    EXIT_OK,
    EXIT_USAGE,
    bootstrap,
    emit_json,
    plugin_root,
    usage,
)
from kb_lib.gitops import GitError, init_main  # noqa: E402
from kb_lib.kb_meta import DOMAIN_CODE  # noqa: E402
from kb_lib.yaml_lite import load_yaml  # noqa: E402
from preflight import main as preflight_main  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--path")
    parser.add_argument("--domain-name")
    parser.add_argument("--domain-code")
    parser.add_argument("--system", action="append", default=[])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.path or not args.domain_name or not args.domain_code:
        usage("用法：init_kb.py --path <dir> --domain-name <name> --domain-code <code> [--system <name>]... [--json]")
    if not DOMAIN_CODE.fullmatch(args.domain_code):
        usage("领域 code 须匹配 ^[A-Z][A-Z0-9]{1,15}$")
    if not str(args.domain_name).strip():
        usage("领域名不能为空")

    if preflight_main([], quiet=True) != EXIT_OK:
        _fail(args.json, "运行前检查失败")
        return EXIT_FAIL

    root = plugin_root()
    template = root / "templates" / "kb"
    if not template.is_dir():
        _fail(args.json, "模板缺失")
        return EXIT_FAIL

    target = Path(args.path).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    if target.exists() and (target / "KB.yaml").is_file():
        _fail(args.json, "目标已是知识库")
        return EXIT_FAIL
    target.mkdir(parents=True, exist_ok=True)

    created: list[str] = []
    for src in sorted(template.rglob("*")):
        rel = src.relative_to(template)
        dest = target / rel
        if src.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        created.append(rel.as_posix())

    _write_kb_yaml(target / "KB.yaml", args.domain_name.strip(), args.domain_code, args.system)
    if "KB.yaml" not in created:
        created.append("KB.yaml")

    git_initialized = False
    if not (target / ".git").exists():
        try:
            init_main(target)
            git_initialized = True
        except GitError:
            _fail(args.json, "无法初始化 Git 仓库")
            return EXIT_FAIL

    created = sorted(set(created))
    if args.json:
        emit_json(
            {
                "root": str(target),
                "created": created,
                "git_initialized": git_initialized,
            }
        )
    else:
        for item in created:
            sys.stdout.write(item + "\n")
    return EXIT_OK


def _write_kb_yaml(path: Path, domain_name: str, domain_code: str, systems: list[str]) -> None:
    data = load_yaml(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        data = {}
    system_lines = " []" if not systems else ""
    lines = [
        "format_version: 1",
        "scope:",
        "  domains:",
        f"    - name: {_yaml_scalar(domain_name)}",
        f"      code: {domain_code}",
        "  systems:" + system_lines,
    ]
    if systems:
        for name in systems:
            lines.append(f"    - {_yaml_scalar(name)}")
    lines.extend(
        [
            "maintainers:",
            "  - name: 待指定",
            "    role: owner",
            "domain_owners: []",
            "stale_days: 90",
            "mirror_sync_minutes: 15",
            "review_timeout_workdays: 5",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _yaml_scalar(value: str) -> str:
    text = str(value).strip()
    if text == "" or any(ch in text for ch in ":#[]{},&*!|>'\"") or text[:1] in "-?":
        return json_quote(text)
    return text


def json_quote(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _fail(as_json: bool, reason: str) -> None:
    if as_json:
        emit_json({"ok": False, "reason": reason})
    else:
        sys.stderr.write(reason + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
