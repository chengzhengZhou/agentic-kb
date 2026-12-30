"""List, check and apply proposals in the maintainer's working copy (P2 design, section 4).

File operations only. Committing, pushing and the merge request stay with the agent following
workflows/review.md, so this module never writes to a remote.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any

from .cli import load_version_policy
from .entries import knowledge_markdown, parse_entries_from_text, parse_sources_from_text, source_links
from .gitops import GitError, resolve_trunk, run_git, show_file
from .kb_meta import MetaError, domain_codes, load_kb_yaml
from .ids import format_id, parse_id
from .lint_kb import Finding, run_kb_lint
from .lint_proposal import (
    ADOPTING_DECISIONS,
    DECISIONS,
    PROPOSAL_ID_RE,
    lint_proposal_text,
    parse_proposal,
)
from .proposal import PROPOSAL_BRANCH_PREFIX, submitter_name

PROPOSAL_DIR = "proposals"
# type -> (folder, Chinese name). TERM lives in knowledge/terms.md.
TYPE_FOLDERS = {
    "DOM": ("domains", "领域"),
    "RULE": ("rules", "业务规则"),
    "FLOW": ("flows", "流程"),
    "SYS": ("systems", "系统"),
    "DATA": ("data", "数据"),
    "DECISION": ("decisions", "决策"),
    "CONSTRAINT": ("constraints", "约束与风险"),
}
FIELD_LINE = {
    "审核决定": r"^- 审核决定：.*$",
    "审核人": r"^- 审核人：.*$",
    "审核日期": r"^- 审核日期：.*$",
    "对应条目编号": r"^- 对应条目编号：.*$",
    "修改说明": r"^- 修改说明：.*$",
}


class ReviewError(RuntimeError):
    def __init__(self, reason: str, detail: str = "", fix: str = "") -> None:
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail
        self.fix = fix


def _require_work_copy(work: Path) -> Path:
    root = work.expanduser()
    if not (root / "KB.yaml").is_file() or not (root / ".git").exists():
        raise ReviewError("not_work_copy", f"不是知识仓库工作副本：{work}")
    return root


def fetch_proposals(work: Path) -> int:
    """Fetch every proposal branch into refs/remotes/origin/proposal/*. Returns the count fetched."""
    root = _require_work_copy(work)
    proc = run_git(
        ["fetch", "--quiet", "origin", f"+refs/heads/{PROPOSAL_BRANCH_PREFIX}*:refs/remotes/origin/{PROPOSAL_BRANCH_PREFIX}*"],
        cwd=root,
        check=False,
    )
    if proc.returncode != 0:
        raise ReviewError("remote_failed", (proc.stderr or "拉取提案分支失败").strip()[:200], "确认知识仓库的远端地址可用后重试")
    return len(proposal_refs(root))


def proposal_refs(work: Path) -> list[tuple[str, str]]:
    proc = run_git(["for-each-ref", "--format=%(refname:short) %(objectname)", f"refs/remotes/origin/{PROPOSAL_BRANCH_PREFIX}"], cwd=work, check=False)
    items: list[tuple[str, str]] = []
    for line in proc.stdout.splitlines():
        ref, _, sha = line.partition(" ")
        name = ref.strip().rsplit("/", 1)[-1]
        if PROPOSAL_ID_RE.fullmatch(name):
            items.append((name, sha.strip()))
    return sorted(items)


def proposal_text(work: Path, proposal_id: str, commit: str | None = None) -> str | None:
    root = _require_work_copy(work)
    sha = commit or f"refs/remotes/origin/{PROPOSAL_BRANCH_PREFIX}{proposal_id}"
    proc = run_git(["show", f"{sha}:{PROPOSAL_DIR}/{proposal_id}.md"], cwd=root, check=False)
    return proc.stdout if proc.returncode == 0 else None


def list_pending(work: Path) -> dict[str, Any]:
    root = _require_work_copy(work)
    fetch_proposals(root)
    trunk, trunk_commit = resolve_trunk(root)
    pending: list[dict[str, Any]] = []
    decided: list[str] = []
    for proposal_id, sha in proposal_refs(root):
        merged = run_git(["merge-base", "--is-ancestor", sha, trunk_commit], cwd=root, check=False).returncode == 0
        record = show_file(root, trunk_commit, f"{PROPOSAL_DIR}/{proposal_id}.md") if run_git(
            ["cat-file", "-e", f"{trunk_commit}:{PROPOSAL_DIR}/{proposal_id}.md"], cwd=root, check=False
        ).returncode == 0 else ""
        if record:
            decision = _decision_in(record)
            if decision and decision != "待审":
                decided.append(proposal_id)
                continue
        text = proposal_text(root, proposal_id, sha)
        item: dict[str, Any] = {"proposal_id": proposal_id, "commit": sha, "merged": merged}
        if text is None:
            item["problem"] = "分支上没有提案文件"
        else:
            proposal = parse_proposal(text, f"{PROPOSAL_DIR}/{proposal_id}.md")
            fields = proposal["fields"]
            item.update(
                {
                    "source": fields.get("来源", ""),
                    "kind": fields.get("类型", ""),
                    "submitter": fields.get("提交人", ""),
                    "submitted": fields.get("提交日期", ""),
                    "entries": [entry.entry_id for entry in proposal["entries"]],
                }
            )
        pending.append(item)
    return {"ok": True, "trunk": trunk, "pending": pending, "decided": decided}


def _decision_in(record: str) -> str:
    match = re.search(r"^- 审核决定：(.*)$", record, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def check_proposal(work: Path, proposal_id: str) -> dict[str, Any]:
    root = _require_work_copy(work)
    _validate_id(proposal_id)
    ref = f"refs/remotes/origin/{PROPOSAL_BRANCH_PREFIX}{proposal_id}"
    if run_git(["rev-parse", "--verify", "--quiet", ref], cwd=root, check=False).returncode != 0:
        raise ReviewError("proposal_missing", f"远端没有提案分支：{proposal_id}", "先执行 review.py list 拉取提案分支")
    _trunk, trunk_commit = resolve_trunk(root)
    sha = run_git(["rev-parse", ref], cwd=root).stdout.strip()
    changed = [line.strip() for line in run_git(["diff", "--name-only", f"{trunk_commit}..{sha}"], cwd=root).stdout.splitlines() if line.strip()]
    expected = f"{PROPOSAL_DIR}/{proposal_id}.md"
    out_of_scope = [item for item in changed if not item.startswith(f"{PROPOSAL_DIR}/")]
    text = proposal_text(root, proposal_id, sha)
    if text is None:
        raise ReviewError("proposal_missing", f"分支上没有提案文件：{expected}")
    try:
        findings, fail_count = lint_proposal_text(text, expected, root)
    except MetaError as exc:
        raise ReviewError("kb_unreadable", f"KB.yaml 无法解析：{exc}") from exc
    extra = [item for item in changed if item != expected]
    if extra:
        findings.append(Finding("FAIL", "proposal_files", expected, 1, "提案分支还改了其它文件：" + ", ".join(extra)))
    ok = fail_count == 0 and not out_of_scope
    proposal = parse_proposal(text, expected)
    return {
        "ok": ok,
        "proposal_id": proposal_id,
        "commit": sha,
        "fail_count": fail_count,
        "findings": [item.render() for item in findings],
        "changed_files": changed,
        "out_of_scope": out_of_scope,
        "fields": proposal["fields"],
        "entries": [entry.entry_id for entry in proposal["entries"]],
    }


def apply_proposal(
    work: Path,
    proposal_id: str,
    decision: str,
    reviewer: str | None = None,
    note: str = "",
    confidence: str | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Write the review decision and, for adopting decisions, land the draft entries in knowledge/."""
    root = _require_work_copy(work)
    _validate_id(proposal_id)
    if decision not in DECISIONS:
        raise ReviewError("bad_decision", f"审核决定取值非法：{decision}", "取值为 " + "、".join(DECISIONS))
    if confidence and confidence not in {"confirmed", "inferred"}:
        raise ReviewError("bad_confidence", f"置信度取值非法：{confidence}", "取值为 confirmed 或 inferred")
    check = check_proposal(root, proposal_id)
    if decision in ADOPTING_DECISIONS and not check["ok"]:
        raise ReviewError("check_failed", "；".join(check["findings"][:5]), "自动检查未通过的提案只能退回或驳回")
    text = proposal_text(root, proposal_id, check["commit"]) or ""
    proposal = parse_proposal(text, f"{PROPOSAL_DIR}/{proposal_id}.md")
    day = (today or date.today()).isoformat()
    who = reviewer or submitter_name()
    files: list[str] = []
    entry_ids: list[str] = []
    if decision in ADOPTING_DECISIONS:
        entry_ids, files = _land_entries(root, proposal, proposal_id, day, confidence)
    record = _rewrite_record(text, decision, who, day, entry_ids, note)
    record_path = root / PROPOSAL_DIR / f"{proposal_id}.md"
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(record, encoding="utf-8")
    rel = f"{PROPOSAL_DIR}/{proposal_id}.md"
    if rel not in files:
        files.append(rel)
    files.append(_append_changelog(root, proposal, proposal_id, decision, entry_ids, day))
    findings, fail_count = run_kb_lint(root)
    return {
        "ok": True,
        "proposal_id": proposal_id,
        "decision": decision,
        "reviewer": who,
        "entries": entry_ids,
        "files": files,
        "lint_fail": fail_count,
        "lint_findings": [item.render() for item in findings],
    }


def _validate_id(proposal_id: str) -> None:
    if not PROPOSAL_ID_RE.fullmatch(proposal_id):
        raise ReviewError("bad_id", f"提案编号格式非法：{proposal_id}")


def _next_id(root: Path, meta: dict, kind: str, domain: str) -> str:
    used = 0
    for path in knowledge_markdown(root):
        for entry in parse_entries_from_text(path.read_text(encoding="utf-8"), path.name):
            parsed = parse_id(entry.entry_id)
            if parsed and parsed[0] == kind and parsed[1] == domain and parsed[2] > used:
                used = parsed[2]
    return format_id(kind, domain, used + 1)


def _land_entries(root: Path, proposal: dict, proposal_id: str, day: str, confidence: str | None) -> tuple[list[str], list[str]]:
    meta = load_kb_yaml(root)
    codes = set(domain_codes(meta))
    source_ids = {item.source_id for item in parse_sources_from_text((root / "sources" / "source-index.md").read_text(encoding="utf-8"))}
    files: list[str] = []
    entry_ids: list[str] = []
    qa_source = proposal["fields"].get("来源") == "问答反馈"
    qa_id = proposal_id.lower()
    qa_used = False
    for entry in proposal["entries"]:
        parsed = parse_id(entry.entry_id)
        if not parsed:
            raise ReviewError("bad_draft", f"条目草稿编号非法：{entry.entry_id}")
        kind, domain, _num = parsed
        if domain not in codes:
            raise ReviewError("bad_draft", f"条目草稿的领域未登记：{domain}")
        if not entry.title:
            raise ReviewError("bad_draft", "条目草稿缺少标题")
        entry_id = _next_id(root, meta, kind, domain)
        target = root / "knowledge" / "terms.md" if kind == "TERM" else root / "knowledge" / TYPE_FOLDERS[kind][0] / f"{domain.lower()}.md"
        rel = target.relative_to(root).as_posix()
        depth = rel.count("/")
        prefix = "../" * depth
        if qa_source and entry.fields.get("来源") == proposal_id:
            link = f"[{qa_id}]({prefix}sources/source-index.md#{qa_id})"
            qa_used = True
        else:
            anchors = [anchor for _href, anchor in source_links(entry.fields.get("来源", ""))]
            if not anchors:
                raise ReviewError("bad_draft", f"条目草稿 {entry.entry_id} 的来源不是链接")
            link = f"[{anchors[0]}]({prefix}sources/source-index.md#{anchors[0]})"
        lines = [f"### {entry_id} {entry.title}", ""]
        conf = confidence or entry.fields.get("置信度", "")
        for name in ("状态", "置信度", "视角"):
            value = conf if name == "置信度" and conf else entry.fields.get(name, "")
            lines.append(f"- {name}：{value}")
        if entry.entry_id.startswith("TERM") and entry.fields.get("别名"):
            lines.append(f"- 别名：{entry.fields['别名']}")
        lines += [
            f"- 来源：{link}",
            f"- 来源版本：{entry.fields.get('来源版本', '')}",
            f"- 首次记录：{day}",
            f"- 最近验证：{day}",
            f"- 替代：{entry.fields.get('替代') or '无'}",
            "",
            f"结论：{entry.fields.get('结论', '')}",
            "",
        ]
        if not target.exists():
            label = "术语" if kind == "TERM" else f"{domain} 的{TYPE_FOLDERS[kind][1]}"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(f"# {label}\n\n", encoding="utf-8")
            _add_index_row(root, rel, label)
        body = target.read_text(encoding="utf-8").rstrip("\n")
        target.write_text(body + "\n\n" + "\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
        entry_ids.append(entry_id)
        if rel not in files:
            files.append(rel)
    if qa_used and qa_id not in source_ids:
        _register_source(root, qa_id, proposal_id)
        files.append("sources/source-index.md")
    index = "knowledge/index.md"
    if index not in files and any(item.startswith("knowledge/") and item != index for item in files):
        files.append(index)
    return entry_ids, files


def _add_index_row(root: Path, rel: str, label: str) -> None:
    """Index rows name files relative to knowledge/, e.g. rules/sample.md."""
    index = root / "knowledge" / "index.md"
    text = index.read_text(encoding="utf-8")
    row_rel = rel.removeprefix("knowledge/")
    if f"| {row_rel} |" in text:
        return
    row = f"| {row_rel} | {label} | 涉及{label}时 |"
    index.write_text(text.rstrip("\n") + "\n" + row + "\n", encoding="utf-8")


def _register_source(root: Path, source_id: str, proposal_id: str) -> None:
    path = root / "sources" / "source-index.md"
    block = [
        "",
        f"## {source_id}",
        "",
        "- 类型：问答反馈",
        f"- 名称：提案 {proposal_id}",
        f"- 获取位置：提案记录 {PROPOSAL_DIR}/{proposal_id}.md",
        "- 访问要求：公开",
        "- 可用性：available",
    ]
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(block) + "\n", encoding="utf-8")


def _rewrite_record(text: str, decision: str, reviewer: str, day: str, entry_ids: list[str], note: str) -> str:
    values = {
        "审核决定": decision,
        "审核人": reviewer,
        "审核日期": day,
        "对应条目编号": "、".join(entry_ids) if entry_ids else "无",
        "修改说明": re.sub(r"\s+", " ", note).strip() or "无",
    }
    for name, value in values.items():
        replacement = f"- {name}：{value}"
        if re.search(FIELD_LINE[name], text, flags=re.MULTILINE):
            text = re.sub(FIELD_LINE[name], replacement, text, count=1, flags=re.MULTILINE)
        else:
            text = text.replace("## 待确认问题", replacement + "\n\n## 待确认问题", 1)
    return text


def _append_changelog(root: Path, proposal: dict, proposal_id: str, decision: str, entry_ids: list[str], day: str) -> str:
    path = root / "changelog.md"
    version = str(load_version_policy().get("plugin_version", ""))
    lines = [
        f"## {day} 提案审核 {proposal_id}",
        "",
        f"- 插件版本：{version}",
        f"- 审核决定：{decision}",
        f"- 新增：{'、'.join(entry_ids) if entry_ids else '无'}",
        f"- 提交人：{proposal['fields'].get('提交人', '')}",
        "",
    ]
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + "\n".join(lines), encoding="utf-8")
    return "changelog.md"


__all__ = [
    "ADOPTING_DECISIONS",
    "DECISIONS",
    "ReviewError",
    "apply_proposal",
    "check_proposal",
    "fetch_proposals",
    "list_pending",
    "proposal_refs",
    "proposal_text",
]
