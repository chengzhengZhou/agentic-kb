#!/usr/bin/env python3
"""Judge P1 acceptance without calling a host: ingest, incremental, proposal."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parents[1]
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

from kb_lib.entries import parse_entries_from_text, parse_sources_from_text, source_links, knowledge_markdown  # noqa: E402
from kb_lib.ids import expected_prefix  # noqa: E402
from kb_lib.lint_proposal import PROPOSAL_REQUIRED, parse_proposal  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("command", choices=["ingest", "incremental", "proposal", "all"])
    parser.add_argument("--kb-root")
    parser.add_argument("--before")
    parser.add_argument("--after")
    parser.add_argument("--work")
    parser.add_argument("--remote")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--expected", help="替换默认的预期文件，用于真实来源的修订号与回放不同的情况")
    args = parser.parse_args(argv)
    want_json = args.json or args.command == "all"

    if args.command == "ingest":
        result = _ingest(args.kb_root, args.expected)
    elif args.command == "incremental":
        result = _incremental(args.before, args.after, args.expected)
    elif args.command == "proposal":
        result = _proposal(args.work, args.remote, args.expected)
    else:
        result = {
            "ingest": _ingest(args.kb_root, None),
            "incremental": _incremental(args.kb_root, args.after, None),
            "proposal": _proposal(args.work, args.remote, None),
        }
        result["ok"] = all(item["ok"] for item in result.values() if isinstance(item, dict))
    return _finish(want_json, 0 if result.get("ok") else 1, result)


def _finish(want_json: bool, code: int, payload: dict) -> int:
    if want_json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(f"{'PASS' if code == 0 else 'FAIL'} {json.dumps(payload, ensure_ascii=False)}\n")
    return code


def _entries(kb_root: Path | None) -> list[dict]:
    if kb_root is None or not kb_root.is_dir():
        return []
    items: list[dict] = []
    for path in knowledge_markdown(kb_root):
        rel = path.relative_to(kb_root).as_posix()
        if rel in {"knowledge/overview.md", "knowledge/index.md"}:
            continue
        for entry in parse_entries_from_text(path.read_text(encoding="utf-8"), rel):
            anchors = [anchor for _href, anchor in source_links(entry.fields.get("来源", ""))]
            items.append(
                {
                    "id": entry.entry_id,
                    "type": expected_prefix(rel),
                    "title": entry.title,
                    "conclusion": entry.fields.get("结论", ""),
                    "status": entry.fields.get("状态", ""),
                    "confidence": entry.fields.get("置信度", ""),
                    "perspective": entry.fields.get("视角", ""),
                    "version": entry.fields.get("来源版本", ""),
                    "verified": entry.fields.get("最近验证", ""),
                    "sources": anchors,
                }
            )
    return items


def _matches(entry: dict, want: dict, source: str | None) -> bool:
    if entry["type"] != want["type"]:
        return False
    if source is not None and source not in entry["sources"]:
        return False
    if not all(key in entry["title"] for key in want.get("title_keys", [])):
        return False
    if not all(key in entry["conclusion"] for key in want.get("conclusion_keys", [])):
        return False
    for name in ("perspective", "confidence"):
        if name in want and entry[name] != want[name]:
            return False
    return True


def _lint(kb_root: Path, mode: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(PLUGIN_ROOT / "scripts" / "lint.py"), "--kb-root", str(kb_root), "--mode", mode],
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return proc.returncode, lines[-1] if lines else ""


def _ingest(kb_root: str | None, expected: str | None = None) -> dict:
    expected_path = Path(expected) if expected else HERE / "expected-entries.json"
    if not kb_root or not Path(kb_root).is_dir() or not expected_path.is_file():
        return {"ok": False, "reason": "缺少知识库或 expected-entries.json"}
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    entries = _entries(Path(kb_root))
    missing: list[str] = []
    checked = 0
    for source, spec in expected["sources"].items():
        for want in spec["entries"]:
            checked += 1
            if not any(_matches(entry, want, source) for entry in entries):
                missing.append(f"{source}: {want['type']} {'/'.join(want['title_keys'])}")
    code, summary = _lint(Path(kb_root), "kb")
    ok = not missing and code == 0
    return {"ok": ok, "checked": checked, "missing": missing, "lint": summary, "lint_exit": code}


def _source_read_at(kb_root: Path, source: str) -> str:
    path = kb_root / "sources" / "source-index.md"
    for item in parse_sources_from_text(path.read_text(encoding="utf-8")):
        if item.source_id == source:
            return item.fields.get("最近读取", "")
    return ""


def _incremental(before: str | None, after: str | None, expected: str | None = None) -> dict:
    expected_path = Path(expected) if expected else HERE / "incremental.json"
    if not before or not after or not Path(before).is_dir() or not Path(after).is_dir() or not expected_path.is_file():
        return {"ok": False, "reason": "缺少 --before、--after 或 incremental.json"}
    spec = json.loads(expected_path.read_text(encoding="utf-8"))
    source = spec["source"]
    old_entries = _entries(Path(before))
    new_entries = _entries(Path(after))
    read_at = _source_read_at(Path(after), source)
    problems: list[str] = []

    want = dict(spec["changed"])
    want["title_keys"] = spec["changed"].get("title_keys_after") or spec["changed"]["title_keys"]
    changed = [entry for entry in new_entries if _matches(entry, want, source)]
    if not changed:
        problems.append("变化后的条目没有找到")
    else:
        if f"revision {spec['to_revision']}" not in changed[0]["version"]:
            problems.append(f"变化后的条目来源版本不是 revision {spec['to_revision']}：{changed[0]['version']}")
    for want in spec["unchanged"]:
        before_hits = [entry for entry in old_entries if _matches(entry, want, source)]
        if not before_hits:
            problems.append(f"变化前的条目没有找到：{'/'.join(want['title_keys'])}")
            continue
        old = before_hits[0]
        same = next((entry for entry in new_entries if entry["id"] == old["id"]), None)
        if same is None:
            problems.append(f"条目在变化后消失：{old['id']}")
            continue
        if read_at and same["verified"] != read_at:
            problems.append(f"{old['id']} 最近验证没有更新为 {read_at}：{same['verified']}")
        if same["conclusion"] != old["conclusion"]:
            problems.append(f"{old['id']} 结论被改动")
        if f"revision {spec['from_revision']}" not in same["version"]:
            problems.append(f"{old['id']} 来源版本被改动：{same['version']}")
    return {"ok": not problems, "change_type": spec["change_type"], "problems": problems}


def _proposal(work: str | None, remote: str | None, expected: str | None = None) -> dict:
    expected_path = Path(expected) if expected else HERE / "expected-proposal.json"
    if not work or not Path(work).is_dir() or not expected_path.is_file():
        return {"ok": False, "reason": "缺少 --work 或 expected-proposal.json"}
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    root = Path(work)
    files = sorted((root / "proposals").glob("PROP-*.md")) if (root / "proposals").is_dir() else []
    problems: list[str] = []
    if len(files) != 1:
        return {"ok": False, "reason": f"提案文件须恰好一个，当前 {len(files)} 个"}
    code, summary = _lint(root, "proposal")
    if code != 0:
        problems.append(f"草稿检查未通过：{summary}")
    proposal = parse_proposal(files[0].read_text(encoding="utf-8"), files[0].name)
    fields = proposal["fields"]
    for name in PROPOSAL_REQUIRED + ("问题", "使用者原话", "相关条目", "证据"):
        if not fields.get(name):
            problems.append(f"缺少字段 {name}")
    if fields.get("类型") != expected["kind"]:
        problems.append(f"类型不是 {expected['kind']}：{fields.get('类型')}")
    for key in expected["question_keys"]:
        if key not in fields.get("问题", ""):
            problems.append(f"问题里没有 {key}")
    for key in expected["user_words_keys"]:
        if key not in fields.get("使用者原话", ""):
            problems.append(f"使用者原话里没有 {key}")
    for want in expected["entries"]:
        hit = False
        for entry in proposal["entries"]:
            if entry.entry_id.startswith(want["type"] + "-") and all(k in entry.title for k in want["title_keys"]) \
                    and all(k in entry.fields.get("结论", "") for k in want["conclusion_keys"]) \
                    and entry.fields.get("置信度") == want["confidence"]:
                hit = True
        if not hit:
            problems.append(f"条目草稿没有产出：{want['type']} {'/'.join(want['title_keys'])}")
    proposal_id = files[0].stem
    remote_ok = None
    if remote:
        proc = subprocess.run(
            [sys.executable, str(PLUGIN_ROOT / "scripts" / "proposal.py"), "list", "--repository", remote, "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        try:
            listed = json.loads(proc.stdout).get("proposals", [])
        except json.JSONDecodeError:
            listed = []
        remote_ok = any(item.get("proposal_id") == proposal_id for item in listed)
        if not remote_ok:
            problems.append("远端待审核列表里没有该提案")
    return {"ok": not problems, "proposal_id": proposal_id, "lint": summary, "remote_listed": remote_ok, "problems": problems}


if __name__ == "__main__":
    raise SystemExit(main())
