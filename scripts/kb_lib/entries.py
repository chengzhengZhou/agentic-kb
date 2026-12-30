"""Parse knowledge entries, sources, and the file-level index."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .ids import ID_RE, SOURCE_ID

HEADING_RE = re.compile(r"^###\s+(\S+)(?:\s+(.*))?$")
FIELD_RE = re.compile(r"^-\s+([^：:]+)[：:](.*)$")
SOURCE_HEADING_RE = re.compile(r"^##\s+(\S+)\s*$")
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATE_RE = r"\d{4}-\d{2}-\d{2}"
_ONE_VERSION = rf"(commit [0-9a-fA-F]+|revision \d+|sha256 [0-9a-fA-F]+|确认 {_DATE_RE})（{_DATE_RE} 读取）"
# One version per source, separated by "；" when an entry has several sources (P2 cross-check).
SOURCE_VERSION_RE = re.compile(rf"^{_ONE_VERSION}(；{_ONE_VERSION})*$")
# Version without the read-date suffix, used by sources/source-index.md.
SOURCE_VERSION_BASE_RE = re.compile(
    r"^(commit [0-9a-fA-F]+|revision \d+|sha256 [0-9a-fA-F]{64})$"
)

STATUSES = {
    "active",
    "inferred",
    "disputed",
    "candidate-deprecated",
    "deprecated",
    "superseded",
    "unknown",
}
CONFIDENCE = {"confirmed", "inferred", "low"}
PERSPECTIVES = {"现状", "规划"}
SOURCE_TYPES = {"用户确认", "文档", "代码仓库", "表格", "妙记", "问答反馈"}
AVAILABILITY = {"available", "requires-access", "needs-relocation"}

REQUIRED_ENTRY_FIELDS = (
    "状态",
    "置信度",
    "视角",
    "来源",
    "来源版本",
    "首次记录",
    "最近验证",
    "替代",
    "结论",
)
REQUIRED_SOURCE_FIELDS = ("类型", "名称", "获取位置", "访问要求", "可用性")


@dataclass
class Entry:
    entry_id: str
    title: str
    path: str
    line: int
    fields: dict[str, str] = field(default_factory=dict)
    field_lines: dict[str, int] = field(default_factory=dict)
    raw_heading: str = ""


@dataclass
class Source:
    source_id: str
    path: str
    line: int
    fields: dict[str, str] = field(default_factory=dict)
    field_lines: dict[str, int] = field(default_factory=dict)


def parse_entries_from_text(text: str, relpath: str) -> list[Entry]:
    lines = text.splitlines()
    starts: list[int] = []
    for i, line in enumerate(lines):
        if line.startswith("### "):
            starts.append(i)
    entries: list[Entry] = []
    for idx, start in enumerate(starts):
        end = starts[idx + 1] if idx + 1 < len(starts) else len(lines)
        heading = lines[start]
        match = HEADING_RE.match(heading)
        entry_id = match.group(1) if match else ""
        title = (match.group(2) or "").strip() if match else ""
        entry = Entry(
            entry_id=entry_id,
            title=title,
            path=relpath,
            line=start + 1,
            raw_heading=heading,
        )
        conclusion_parts: list[str] = []
        in_conclusion = False
        for offset, line in enumerate(lines[start + 1 : end], start + 2):
            if in_conclusion:
                conclusion_parts.append(line)
                continue
            field_match = FIELD_RE.match(line)
            if field_match:
                name = field_match.group(1).strip()
                value = field_match.group(2).strip()
                if name == "结论" or line.startswith("- 结论："):
                    entry.fields["结论"] = value
                    entry.field_lines["结论"] = offset
                    in_conclusion = True
                    if value:
                        conclusion_parts.append(value)
                    continue
                entry.fields[name] = value
                entry.field_lines[name] = offset
                continue
            if line.startswith("结论："):
                entry.fields["结论"] = line[len("结论：") :].strip()
                entry.field_lines["结论"] = offset
                in_conclusion = True
                conclusion_parts.append(entry.fields["结论"])
        if "结论" in entry.fields and conclusion_parts:
            # Keep the first conclusion line; extra lines stay attached for length checks only.
            pass
        entries.append(entry)
    return entries


def parse_sources_from_text(text: str, relpath: str = "sources/source-index.md") -> list[Source]:
    lines = text.splitlines()
    starts: list[int] = []
    for i, line in enumerate(lines):
        if SOURCE_HEADING_RE.match(line):
            starts.append(i)
    sources: list[Source] = []
    for idx, start in enumerate(starts):
        end = starts[idx + 1] if idx + 1 < len(starts) else len(lines)
        heading = SOURCE_HEADING_RE.match(lines[start])
        source_id = heading.group(1) if heading else ""
        source = Source(source_id=source_id, path=relpath, line=start + 1)
        for offset, line in enumerate(lines[start + 1 : end], start + 2):
            field_match = FIELD_RE.match(line)
            if field_match:
                name = field_match.group(1).strip()
                source.fields[name] = field_match.group(2).strip()
                source.field_lines[name] = offset
        sources.append(source)
    return sources


def parse_index(text: str) -> tuple[list[str] | None, list[dict[str, str]], int]:
    """Return (header cells or None, rows, header line number)."""
    lines = text.splitlines()
    header_line = 0
    header: list[str] | None = None
    rows: list[dict[str, str]] = []
    for i, line in enumerate(lines, 1):
        if not line.strip().startswith("|"):
            if header is not None and rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            header_line = i
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
            continue
        row = {}
        for idx, name in enumerate(header):
            row[name] = cells[idx] if idx < len(cells) else ""
        row["_line"] = str(i)
        rows.append(row)
    return header, rows, header_line


def extract_links(text: str) -> list[tuple[int, str, str]]:
    found: list[tuple[int, str, str]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in LINK_RE.finditer(line):
            found.append((lineno, match.group(1), match.group(2)))
    return found


def markdown_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    for line in text.splitlines():
        match = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if not match:
            continue
        title = match.group(2).strip()
        anchors.add(title)
        anchors.add(slugify(title))
        # Entry headings: anchor may be the id or the full title.
        id_match = re.match(r"^(\S+)", title)
        if id_match:
            anchors.add(id_match.group(1))
            anchors.add(slugify(id_match.group(1)))
    return anchors


def slugify(title: str) -> str:
    value = title.strip().lower()
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    value = re.sub(r"\s+", "-", value)
    return value


def iter_markdown_files(kb_root: Path) -> list[Path]:
    files: list[Path] = []
    for path in kb_root.rglob("*.md"):
        if any(part in {".git", ".cache"} for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def knowledge_markdown(kb_root: Path) -> list[Path]:
    root = kb_root / "knowledge"
    if not root.is_dir():
        return []
    files = []
    for path in root.rglob("*.md"):
        files.append(path)
    return sorted(files)


def relpath(kb_root: Path, path: Path) -> str:
    return path.resolve().relative_to(kb_root.resolve()).as_posix()


def source_links(value: str) -> list[tuple[str, str]]:
    links = []
    for match in LINK_RE.finditer(value):
        href = match.group(2)
        anchor = ""
        if "#" in href:
            anchor = href.split("#", 1)[1]
        links.append((href, anchor))
    return links


def valid_source_id(value: str) -> bool:
    return bool(SOURCE_ID.fullmatch(value))


def valid_entry_id(value: str) -> bool:
    return bool(ID_RE.fullmatch(value))
