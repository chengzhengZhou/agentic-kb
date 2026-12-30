#!/usr/bin/env python3
"""Judge P2 acceptance without calling a host: code scan, incremental, cross-check, review."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parents[1]
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

from kb_lib.entries import knowledge_markdown, parse_entries_from_text, parse_sources_from_text, source_links  # noqa: E402
from kb_lib.ids import expected_prefix  # noqa: E402
from kb_lib.lint_proposal import parse_proposal  # noqa: E402

SOURCE = "code-sample-svc"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("command", choices=["setup", "scan", "incremental", "cross", "review", "all"])
    parser.add_argument("--dest", help="setup：在哪个目录生成样例代码仓库")
    parser.add_argument("--kb-root")
    parser.add_argument("--before")
    parser.add_argument("--after")
    parser.add_argument("--proposal", help="review：提案编号")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    want_json = args.json or args.command in {"setup", "all"}

    if args.command == "setup":
        result = _setup(args.dest)
    elif args.command == "scan":
        result = _scan(args.kb_root)
    elif args.command == "incremental":
        result = _incremental(args.before, args.after)
    elif args.command == "cross":
        result = _cross(args.kb_root)
    elif args.command == "review":
        result = _review(args.kb_root, args.proposal)
    else:
        result = {
            "scan": _scan(args.kb_root),
            "incremental": _incremental(args.kb_root, args.after),
            "cross": _cross(args.after or args.kb_root),
        }
        result["ok"] = all(item["ok"] for item in result.values() if isinstance(item, dict))
    return _finish(want_json, 0 if result.get("ok") else 1, result)


def _finish(want_json: bool, code: int, payload: dict) -> int:
    if want_json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(f"{'PASS' if code == 0 else 'FAIL'} {json.dumps(payload, ensure_ascii=False)}\n")
    return code


def _setup(dest: str | None) -> dict:
    """Build a two-commit git repository from sample-repo/ and sample-repo-v2/."""
    if not dest:
        return {"ok": False, "reason": "缺少 --dest"}
    target = Path(dest).expanduser()
    if target.exists():
        return {"ok": False, "reason": f"目录已存在：{target}"}
    shutil.copytree(HERE / "sample-repo", target)
    env = dict(os.environ, GIT_AUTHOR_NAME="kb-eval", GIT_AUTHOR_EMAIL="kb-eval@example.com", GIT_COMMITTER_NAME="kb-eval", GIT_COMMITTER_EMAIL="kb-eval@example.com")
    git = lambda *a: subprocess.run(["git", *a], cwd=target, env=env, check=True, capture_output=True, text=True)  # noqa: E731
    git("init", "-q", "-b", "master")
    git("add", ".")
    git("commit", "-q", "-m", "首轮：样例申请服务")
    first = git("rev-parse", "HEAD").stdout.strip()
    for src in sorted((HERE / "sample-repo-v2").rglob("*")):
        if src.is_file():
            shutil.copy2(src, target / src.relative_to(HERE / "sample-repo-v2"))
    git("add", ".")
    git("commit", "-q", "-m", "申请时限改为 5 天，增加确认接口")
    second = git("rev-parse", "HEAD").stdout.strip()
    return {"ok": True, "repo": str(target), "first_commit": first, "second_commit": second}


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
                    "conflict": entry.fields.get("冲突记录", ""),
                    "sources": anchors,
                    "path": rel,
                }
            )
    return items


def _matches(entry: dict, want: dict, source: str | None = None) -> bool:
    if want.get("type") and entry["type"] != want["type"]:
        return False
    if source is not None and source not in entry["sources"]:
        return False
    if not all(key in entry["title"] for key in want.get("title_keys", [])):
        return False
    if not all(key in entry["conclusion"] for key in want.get("conclusion_keys", [])):
        return False
    for name in ("perspective", "confidence", "status"):
        if name in want and entry[name] != want[name]:
            return False
    return True


def _lint(kb_root: Path, mode: str = "kb") -> tuple[int, str, list[str]]:
    proc = subprocess.run(
        [sys.executable, str(PLUGIN_ROOT / "scripts" / "lint.py"), "--kb-root", str(kb_root), "--mode", mode],
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return proc.returncode, lines[-1] if lines else "", lines


def _scan(kb_root: str | None) -> dict:
    expected = json.loads((HERE / "expected-scan.json").read_text(encoding="utf-8"))
    if not kb_root or not Path(kb_root).is_dir():
        return {"ok": False, "reason": "缺少知识库"}
    entries = _entries(Path(kb_root))
    missing = [f"{want['type']} {'/'.join(want['title_keys'])}" for want in expected["entries"] if not any(_matches(entry, want, SOURCE) for entry in entries)]
    unversioned = [entry["id"] for entry in entries if SOURCE in entry["sources"] and "commit " not in entry["version"]]
    systems = [p for p in (Path(kb_root) / "knowledge" / "systems").glob("*.md")]
    conventions = all("## 约定" in p.read_text(encoding="utf-8") for p in systems) if systems else False
    code, summary, _lines = _lint(Path(kb_root))
    ok = not missing and not unversioned and conventions and code == 0
    return {"ok": ok, "checked": len(expected["entries"]), "missing": missing, "unversioned": unversioned, "conventions": conventions, "lint": summary}


def _source_field(kb_root: Path, source: str, name: str) -> str:
    for item in parse_sources(kb_root):
        if item["id"] == source:
            return item["fields"].get(name, "")
    return ""


def parse_sources(kb_root: Path) -> list[dict]:
    path = kb_root / "sources" / "source-index.md"
    items = []
    for source in parse_sources_from_text(path.read_text(encoding="utf-8")):
        items.append({"id": source.source_id, "fields": source.fields})
    return items


def _incremental(before: str | None, after: str | None) -> dict:
    spec = json.loads((HERE / "expected-incremental.json").read_text(encoding="utf-8"))
    if not before or not after or not Path(before).is_dir() or not Path(after).is_dir():
        return {"ok": False, "reason": "缺少 --before 或 --after"}
    old_entries = _entries(Path(before))
    new_entries = _entries(Path(after))
    version = _source_field(Path(after), SOURCE, "版本")
    read_at = _source_field(Path(after), SOURCE, "最近读取")
    problems: list[str] = []
    changed = [entry for entry in new_entries if _matches(entry, spec["changed"], SOURCE)]
    if not changed:
        problems.append("修正后的条目没有找到")
    elif version and version not in changed[0]["version"]:
        problems.append(f"修正后的条目来源版本不是 {version}：{changed[0]['version']}")
    if any(_matches(entry, spec["removed_from_code"], SOURCE) and entry["status"] == "active" for entry in new_entries):
        problems.append("旧时限的代码条目仍为 active")
    if not any(_matches(entry, spec["new_capability"], SOURCE) for entry in new_entries):
        problems.append("新增的对外能力没有登记")
    for want in spec["unchanged"]:
        old_hits = [entry for entry in old_entries if _matches(entry, want, SOURCE)]
        if not old_hits:
            problems.append(f"增量前的条目没有找到：{'/'.join(want['title_keys'])}")
            continue
        old = old_hits[0]
        same = next((entry for entry in new_entries if entry["id"] == old["id"]), None)
        if same is None:
            problems.append(f"条目在增量后消失：{old['id']}")
            continue
        if same["conclusion"] != old["conclusion"]:
            problems.append(f"{old['id']} 结论被改动")
        if read_at and same["verified"] != read_at:
            problems.append(f"{old['id']} 最近验证没有更新为 {read_at}：{same['verified']}")
        if version and version not in same["version"]:
            problems.append(f"{old['id']} 来源版本没有统一更新为 {version}：{same['version']}")
    return {"ok": not problems, "change_type": spec["changed"]["change_type"], "problems": problems}


def _cross(kb_root: str | None) -> dict:
    spec = json.loads((HERE / "expected-cross.json").read_text(encoding="utf-8"))
    if not kb_root or not Path(kb_root).is_dir():
        return {"ok": False, "reason": "缺少知识库"}
    entries = _entries(Path(kb_root))
    results = []
    for case in spec["cases"]:
        hits = [entry for entry in entries if _matches(entry, case, None)]
        problems = []
        if not hits:
            problems.append("条目没有找到")
        else:
            hit = hits[0]
            for source in case["sources"]:
                if source not in hit["sources"]:
                    problems.append(f"来源缺少 {source}")
            if case.get("has_conflict_record") and not hit["conflict"]:
                problems.append("disputed 条目缺少冲突记录")
        results.append({"case": case["name"], "ok": not problems, "problems": problems})
    return {"ok": all(item["ok"] for item in results), "cases": results}


def _review(kb_root: str | None, proposal_id: str | None) -> dict:
    spec = json.loads((HERE / "proposal-fixture.json").read_text(encoding="utf-8"))
    if not kb_root or not proposal_id or not Path(kb_root).is_dir():
        return {"ok": False, "reason": "缺少知识库或 --proposal"}
    root = Path(kb_root)
    problems: list[str] = []
    record = root / "proposals" / f"{proposal_id}.md"
    if not record.is_file():
        return {"ok": False, "reason": f"提案记录不存在：{record}"}
    proposal = parse_proposal(record.read_text(encoding="utf-8"), record.name)
    fields = proposal["fields"]
    want = spec["expected"]
    if fields.get("审核决定") != want["decision"]:
        problems.append(f"审核决定不是 {want['decision']}：{fields.get('审核决定')}")
    landed = [item.strip() for item in fields.get("对应条目编号", "").split("、") if item.strip()]
    if not landed or landed == ["无"]:
        problems.append("对应条目编号为空")
    entries = _entries(root)
    for entry_id in landed:
        hit = next((entry for entry in entries if entry["id"] == entry_id), None)
        if hit is None:
            problems.append(f"落地的条目不存在：{entry_id}")
            continue
        if proposal_id.lower() not in hit["sources"]:
            problems.append(f"{entry_id} 的来源不是该提案")
        if hit["confidence"] != want["confidence"]:
            problems.append(f"{entry_id} 置信度不是 {want['confidence']}：{hit['confidence']}")
    if not any(entry["type"] == want["entry_type"] and all(key in entry["title"] for key in want["title_keys"]) for entry in entries):
        problems.append("落地的条目与预期不一致")
    source_ids = [item["id"] for item in parse_sources(root)]
    if proposal_id.lower() not in source_ids:
        problems.append("来源索引没有登记该提案")
    code, summary, _lines = _lint(root)
    if code != 0:
        problems.append(f"lint 未通过：{summary}")
    return {"ok": not problems, "proposal_id": proposal_id, "landed": landed, "lint": summary, "problems": problems}


if __name__ == "__main__":
    raise SystemExit(main())
