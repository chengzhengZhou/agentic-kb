"""Proposal-draft lint: fail items PF1-PF4 and warnings PW1-PW2 (P1 design, section 5)."""

from __future__ import annotations

import re
from pathlib import Path

from .entries import (
    CONFIDENCE,
    PERSPECTIVES,
    REQUIRED_ENTRY_FIELDS,
    SOURCE_VERSION_RE,
    STATUSES,
    knowledge_markdown,
    parse_entries_from_text,
    source_links,
)
from .ids import ENTRY_TYPES, ID_RE
from .kb_meta import MetaError, domain_codes, load_kb_yaml
from .lint_kb import Finding, _valid_date
from .secrets import line_kinds

PROPOSAL_ID_RE = re.compile(r"^PROP-\d{8}-[0-9a-f]{6}$")
DRAFT_ID_RE = re.compile(r"^(TERM|DOM|RULE|FLOW|SYS|DATA|DECISION|CONSTRAINT)-([A-Z][A-Z0-9]{1,15})-000$")
PROPOSAL_KINDS = {"补充知识", "更正已有条目", "确认待定条目", "决策", "登记知识缺口"}
REFERRING_KINDS = {"更正已有条目", "确认待定条目"}
PROPOSAL_SOURCES = {"问答反馈", "来源入库"}
PROPOSAL_REQUIRED = (
    "来源",
    "类型",
    "提交人",
    "提交日期",
    "审核决定",
    "审核人",
    "审核日期",
    "对应条目编号",
    "修改说明",
    "插件版本",
)
KIND_TO_CODE = {
    "cred": ("secret_cred", "含疑似凭据"),
    "cred-url": ("secret_url", "含带凭据的链接"),
    "path": ("secret_path", "含本机绝对路径"),
}
TITLE_COMMON_MIN = 4
DECISIONS = ("采纳", "修改后采纳", "退回", "驳回")
ADOPTING_DECISIONS = {"采纳", "修改后采纳"}


def parse_proposal(text: str, relpath: str) -> dict:
    """Parse the top-level fields, the open questions and the draft entries."""
    lines = text.splitlines()
    fields: dict[str, str] = {}
    field_lines: dict[str, int] = {}
    heading = ""
    questions: list[str] = []
    section = ""
    draft_lines: list[str] = []
    current: str | None = None
    for lineno, line in enumerate(lines, 1):
        if line.startswith("## "):
            current = None
            section = line[3:].strip()
            continue
        if section == "条目草稿":
            draft_lines.append(line)
            continue
        if section == "待确认问题":
            if line.startswith("- "):
                questions.append(line[2:].strip())
            continue
        if section:
            continue
        if line.startswith("# ") and not heading:
            heading = line[2:].strip()
            continue
        match = re.match(r"^-\s+([^：:]+)[：:](.*)$", line)
        if match:
            current = match.group(1).strip()
            fields[current] = match.group(2).strip()
            field_lines[current] = lineno
            continue
        if current and line.startswith("  "):
            fields[current] += "\n" + line.strip()
    entries = parse_entries_from_text("\n".join(draft_lines), relpath)
    offset = _draft_offset(lines)
    for entry in entries:
        entry.line += offset
        entry.field_lines = {name: line + offset for name, line in entry.field_lines.items()}
    return {
        "heading": heading,
        "fields": fields,
        "field_lines": field_lines,
        "questions": questions,
        "entries": entries,
    }


def _draft_offset(lines: list[str]) -> int:
    for index, line in enumerate(lines):
        if line.startswith("## 条目草稿"):
            return index + 1
    return 0


def run_proposal_lint(kb_root: Path) -> tuple[list[Finding], int]:
    try:
        meta = load_kb_yaml(kb_root)
    except MetaError:
        raise
    codes = set(domain_codes(meta))
    existing = _existing_entries(kb_root)
    perspectives = _existing_perspectives(kb_root)
    findings: list[Finding] = []
    proposals_dir = kb_root / "proposals"
    for path in sorted(proposals_dir.glob("*.md")) if proposals_dir.is_dir() else []:
        rel = path.relative_to(kb_root).as_posix()
        text = path.read_text(encoding="utf-8")
        proposal = parse_proposal(text, rel)
        if proposal["fields"].get("审核决定", "") not in {"", "待审"}:
            continue
        _lint_pending(proposal, rel, text, codes, existing, perspectives, findings)
    findings.sort(key=lambda item: (item.path, item.line, item.level, item.code, item.message))
    fail_count = sum(1 for item in findings if item.level == "FAIL")
    return findings, fail_count


def lint_proposal_text(text: str, rel: str, kb_root: Path) -> tuple[list[Finding], int]:
    """Lint one pending proposal that is not in the working copy yet, for review (P2 design 4.2 step 2)."""
    meta = load_kb_yaml(kb_root)
    codes = set(domain_codes(meta))
    proposal = parse_proposal(text, rel)
    findings: list[Finding] = []
    _lint_pending(proposal, rel, text, codes, _existing_entries(kb_root), _existing_perspectives(kb_root), findings)
    findings.sort(key=lambda item: (item.path, item.line, item.level, item.code, item.message))
    fail_count = sum(1 for item in findings if item.level == "FAIL")
    return findings, fail_count


def _lint_pending(proposal, rel, text, codes, existing, perspectives, findings) -> None:
    _check_fields(proposal, rel, findings)
    _check_entries(proposal, rel, codes, findings)
    _check_refs(proposal, rel, set(existing), findings)
    _check_secrets(text, rel, findings)
    _check_duplicates(proposal, rel, existing, findings)
    _check_evidence(proposal, rel, findings)
    _check_perspective(proposal, rel, perspectives, findings)


def _check_perspective(proposal: dict, rel: str, perspectives: list[tuple[str, str, str]], findings: list[Finding]) -> None:
    """Warn when a draft entry is about the same thing as an existing entry but with the other perspective."""
    for entry in proposal["entries"]:
        view = entry.fields.get("视角", "")
        if view not in PERSPECTIVES or not entry.title:
            continue
        for entry_id, title, existing_view in perspectives:
            if existing_view not in PERSPECTIVES or existing_view == view:
                continue
            common = _longest_common(entry.title, title)
            if len(common) >= TITLE_COMMON_MIN:
                findings.append(
                    Finding(
                        "WARN",
                        "perspective_conflict",
                        rel,
                        entry.line,
                        f"与 {entry_id} 视角矛盾：草稿为{view}，已有条目为{existing_view}，共同片段：{common}",
                    )
                )
                break


def _existing_perspectives(kb_root: Path) -> list[tuple[str, str, str]]:
    items: list[tuple[str, str, str]] = []
    for path in knowledge_markdown(kb_root):
        rel = path.relative_to(kb_root).as_posix()
        if rel in {"knowledge/overview.md", "knowledge/index.md"}:
            continue
        for entry in parse_entries_from_text(path.read_text(encoding="utf-8"), rel):
            if entry.entry_id and ID_RE.fullmatch(entry.entry_id):
                items.append((entry.entry_id, entry.title, entry.fields.get("视角", "")))
    return items


def _check_fields(proposal: dict, rel: str, findings: list[Finding]) -> None:
    fields = proposal["fields"]
    lines = proposal["field_lines"]
    heading = proposal["heading"]
    if not heading.startswith("提案 ") or not PROPOSAL_ID_RE.fullmatch(heading[len("提案 ") :]):
        findings.append(Finding("FAIL", "proposal_field", rel, 1, "提案编号格式非法"))
    for name in PROPOSAL_REQUIRED:
        if not fields.get(name):
            findings.append(Finding("FAIL", "proposal_field", rel, lines.get(name, 1), f"提案缺少字段 {name}"))
    source = fields.get("来源", "")
    if source and source not in PROPOSAL_SOURCES:
        findings.append(
            Finding("FAIL", "proposal_enum", rel, lines.get("来源", 1), f"提案字段 来源 取值非法：{source}")
        )
    kind = fields.get("类型", "")
    if kind and kind not in PROPOSAL_KINDS:
        findings.append(Finding("FAIL", "proposal_enum", rel, lines.get("类型", 1), f"提案字段 类型 取值非法：{kind}"))
    decision = fields.get("审核决定", "")
    if decision and decision != "待审":
        findings.append(
            Finding("FAIL", "proposal_enum", rel, lines.get("审核决定", 1), f"提案字段 审核决定 取值非法：{decision}")
        )
    if source == "问答反馈":
        for name in ("问题", "使用者原话"):
            if not fields.get(name):
                findings.append(
                    Finding("FAIL", "proposal_field", rel, lines.get(name, 1), f"提案缺少字段 {name}")
                )
    for name in ("提交日期", "审核日期"):
        value = fields.get(name, "")
        if value and value != "无" and not _valid_date(value):
            findings.append(
                Finding("FAIL", "proposal_field", rel, lines.get(name, 1), f"提案字段 {name} 格式非法")
            )
    if kind in REFERRING_KINDS and fields.get("相关条目", "无") in {"", "无"}:
        findings.append(
            Finding("FAIL", "proposal_field", rel, lines.get("相关条目", 1), "提案缺少字段 相关条目")
        )


def _check_entries(proposal: dict, rel: str, codes: set[str], findings: list[Finding]) -> None:
    proposal_id = ""
    heading = proposal["heading"]
    if heading.startswith("提案 "):
        proposal_id = heading[len("提案 ") :]
    for entry in proposal["entries"]:
        match = DRAFT_ID_RE.fullmatch(entry.entry_id)
        if not match or not entry.title:
            findings.append(Finding("FAIL", "field_format", rel, entry.line, "字段 编号 格式非法"))
        elif match.group(2) not in codes:
            findings.append(
                Finding("FAIL", "field_format", rel, entry.line, f"编号领域段未登记：{match.group(2)}")
            )
        for name in REQUIRED_ENTRY_FIELDS:
            if name not in entry.fields or entry.fields[name] == "":
                findings.append(Finding("FAIL", "field_missing", rel, entry.line, f"缺少字段 {name}"))
        for name, allowed in (("状态", STATUSES), ("置信度", CONFIDENCE), ("视角", PERSPECTIVES)):
            value = entry.fields.get(name, "")
            if value and value not in allowed:
                findings.append(
                    Finding(
                        "FAIL",
                        "field_enum",
                        rel,
                        entry.field_lines.get(name, entry.line),
                        f"字段 {name} 取值非法：{value}",
                    )
                )
        for name in ("首次记录", "最近验证"):
            value = entry.fields.get(name, "")
            if value and not _valid_date(value):
                findings.append(
                    Finding("FAIL", "field_format", rel, entry.field_lines.get(name, entry.line), f"字段 {name} 格式非法")
                )
        version = entry.fields.get("来源版本", "")
        if version and not SOURCE_VERSION_RE.fullmatch(version):
            findings.append(
                Finding("FAIL", "field_format", rel, entry.field_lines.get("来源版本", entry.line), "字段 来源版本 格式非法")
            )
        source = entry.fields.get("来源", "")
        if source and proposal["fields"].get("来源") == "问答反馈":
            if source != proposal_id:
                findings.append(
                    Finding("FAIL", "field_format", rel, entry.field_lines.get("来源", entry.line), "字段 来源 格式非法")
                )
        elif source and not source_links(source):
            findings.append(
                Finding("FAIL", "field_format", rel, entry.field_lines.get("来源", entry.line), "字段 来源 格式非法")
            )
        if "别名" in entry.fields and not entry.entry_id.startswith("TERM-"):
            findings.append(Finding("FAIL", "field_format", rel, entry.field_lines.get("别名", entry.line), "字段 别名 格式非法"))


def _check_refs(proposal: dict, rel: str, existing: set[str], findings: list[Finding]) -> None:
    value = proposal["fields"].get("相关条目", "")
    if value in {"", "无"}:
        return
    for ref in [item.strip() for item in value.split(",") if item.strip()]:
        if ref not in existing:
            findings.append(
                Finding(
                    "FAIL",
                    "proposal_ref_missing",
                    rel,
                    proposal["field_lines"].get("相关条目", 1),
                    f"引用的条目编号不存在：{ref}",
                )
            )


def _check_secrets(text: str, rel: str, findings: list[Finding]) -> None:
    for lineno, line in enumerate(text.splitlines(), 1):
        for kind in line_kinds(line):
            code, message = KIND_TO_CODE[kind]
            findings.append(Finding("FAIL", code, rel, lineno, message))


def _existing_entries(kb_root: Path) -> dict[str, str]:
    titles: dict[str, str] = {}
    for path in knowledge_markdown(kb_root):
        rel = path.relative_to(kb_root).as_posix()
        if rel in {"knowledge/overview.md", "knowledge/index.md"}:
            continue
        for entry in parse_entries_from_text(path.read_text(encoding="utf-8"), rel):
            if entry.entry_id and ID_RE.fullmatch(entry.entry_id):
                titles[entry.entry_id] = entry.title
    return titles


def _check_duplicates(proposal: dict, rel: str, existing: dict[str, str], findings: list[Finding]) -> None:
    for entry in proposal["entries"]:
        if not entry.title:
            continue
        for entry_id, title in existing.items():
            common = _longest_common(entry.title, title)
            if len(common) >= TITLE_COMMON_MIN:
                findings.append(
                    Finding(
                        "WARN",
                        "possible_duplicate",
                        rel,
                        entry.line,
                        f"可能与 {entry_id} {title} 重复或冲突，共同片段：{common}",
                    )
                )
                break


def _longest_common(a: str, b: str) -> str:
    best = ""
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]:
                k += 1
            if k > len(best):
                best = a[i : i + k]
    return best


def _check_evidence(proposal: dict, rel: str, findings: list[Finding]) -> None:
    if proposal["fields"].get("证据", "无") in {"", "无"}:
        findings.append(Finding("WARN", "no_evidence", rel, proposal["field_lines"].get("证据", 1), "草稿没有附证据"))


__all__ = [
    "Finding",
    "run_proposal_lint",
    "lint_proposal_text",
    "parse_proposal",
    "MetaError",
    "ENTRY_TYPES",
    "PROPOSAL_ID_RE",
    "DECISIONS",
]
