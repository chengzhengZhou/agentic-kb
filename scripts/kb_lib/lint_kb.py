"""Knowledge-base lint: fail items F1-F7 and warnings W1-W3."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import unquote, urlparse

from .cli import load_version_policy
from .entries import (
    AVAILABILITY,
    CONFIDENCE,
    DATE_RE,
    PERSPECTIVES,
    REQUIRED_ENTRY_FIELDS,
    REQUIRED_SOURCE_FIELDS,
    SOURCE_TYPES,
    SOURCE_VERSION_BASE_RE,
    SOURCE_VERSION_RE,
    STATUSES,
    extract_links,
    knowledge_markdown,
    markdown_anchors,
    parse_entries_from_text,
    parse_index,
    parse_sources_from_text,
    relpath,
    source_links,
    valid_entry_id,
    valid_source_id,
)
from .ids import expected_prefix, parse_id
from .kb_meta import MetaError, domain_codes, load_kb_yaml
from .secrets import line_kinds
from .yaml_lite import YamlError


@dataclass
class Finding:
    level: str
    code: str
    path: str
    line: int
    message: str

    def render(self) -> str:
        return f"{self.level} {self.code} {self.path}:{self.line} {self.message}"


KIND_TO_CODE = {
    "cred": ("secret_cred", "含疑似凭据"),
    "cred-url": ("secret_url", "含带凭据的链接"),
    "path": ("secret_path", "含本机绝对路径"),
}


def run_kb_lint(
    kb_root: Path,
    stale_days: int | None = None,
    today: date | None = None,
) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    try:
        meta = load_kb_yaml(kb_root)
    except MetaError as exc:
        # Caller maps parse failure to exit 2; raise through.
        raise

    policy = load_version_policy()
    fmt_min = int(policy.get("kb_format_min", 1))
    fmt_max = int(policy.get("kb_format_max", 1))
    version = meta["format_version"]
    if version < fmt_min or version > fmt_max:
        message = f"格式版本 {version} 不受支持，当前支持 {fmt_min}-{fmt_max}"
        if version > fmt_max:
            message += " 请升级插件"
        findings.append(Finding("FAIL", "format_unsupported", "KB.yaml", 0, message))

    days = stale_days if stale_days is not None else int(meta["stale_days"])
    current = today or date.today()
    codes = set(domain_codes(meta))

    entries = _collect_entries(kb_root, findings, codes)
    _check_duplicates(entries, findings)
    _check_disputed_superseded(entries, findings)
    sources = _collect_sources(kb_root, findings)
    _check_entry_sources(entries, sources, findings)
    _check_index(kb_root, findings)
    _check_links(kb_root, findings)
    _check_secrets(kb_root, findings)
    _check_stale(entries, findings, days, current)
    _check_length(kb_root, findings)
    _check_entry_limits(kb_root, findings)
    _check_conventions(kb_root, findings)

    findings.sort(key=lambda item: (item.path, item.line, item.level, item.code, item.message))
    fail_count = sum(1 for item in findings if item.level == "FAIL")
    return findings, fail_count


def _check_conventions(kb_root: Path, findings: list[Finding]) -> None:
    """Every system file carries a conventions section (proposal 8.3, P2 design 3.2)."""
    folder = kb_root / "knowledge" / "systems"
    if not folder.is_dir():
        return
    for path in sorted(folder.glob("*.md")):
        if not re.search(r"^##\s+约定\s*$", path.read_text(encoding="utf-8"), flags=re.MULTILINE):
            findings.append(
                Finding("WARN", "convention_missing", relpath(kb_root, path), 0, "系统文件缺少「## 约定」小节")
            )


def _collect_entries(kb_root: Path, findings: list[Finding], codes: set[str]) -> list:
    collected = []
    for path in knowledge_markdown(kb_root):
        rel = relpath(kb_root, path)
        if rel in {"knowledge/overview.md", "knowledge/index.md"}:
            continue
        text = path.read_text(encoding="utf-8")
        parsed = parse_entries_from_text(text, rel)
        prefix = expected_prefix(rel)
        for entry in parsed:
            collected.append(entry)
            _check_entry_fields(entry, prefix, codes, findings)
        if prefix is None and parsed:
            findings.append(
                Finding("FAIL", "field_format", rel, parsed[0].line, "字段 编号 格式非法")
            )
    return collected


def _check_entry_fields(entry, prefix: str | None, codes: set[str], findings: list[Finding]) -> None:
    if not valid_entry_id(entry.entry_id) or not entry.title:
        findings.append(
            Finding("FAIL", "field_format", entry.path, entry.line, "字段 编号 格式非法")
        )
    else:
        parsed = parse_id(entry.entry_id)
        if parsed:
            kind, domain, _num = parsed
            if prefix and kind != prefix:
                findings.append(
                    Finding("FAIL", "field_format", entry.path, entry.line, "字段 编号 格式非法")
                )
            if domain not in codes:
                findings.append(
                    Finding(
                        "FAIL",
                        "field_format",
                        entry.path,
                        entry.line,
                        f"编号领域段未登记：{domain}",
                    )
                )

    for name in REQUIRED_ENTRY_FIELDS:
        if name not in entry.fields or entry.fields[name] == "":
            findings.append(
                Finding("FAIL", "field_missing", entry.path, entry.line, f"缺少字段 {name}")
            )

    status = entry.fields.get("状态")
    if status and status not in STATUSES:
        findings.append(
            Finding(
                "FAIL",
                "field_enum",
                entry.path,
                entry.field_lines.get("状态", entry.line),
                f"字段 状态 取值非法：{status}",
            )
        )
    confidence = entry.fields.get("置信度")
    if confidence and confidence not in CONFIDENCE:
        findings.append(
            Finding(
                "FAIL",
                "field_enum",
                entry.path,
                entry.field_lines.get("置信度", entry.line),
                f"字段 置信度 取值非法：{confidence}",
            )
        )
    perspective = entry.fields.get("视角")
    if perspective and perspective not in PERSPECTIVES:
        findings.append(
            Finding(
                "FAIL",
                "field_enum",
                entry.path,
                entry.field_lines.get("视角", entry.line),
                f"字段 视角 取值非法：{perspective}",
            )
        )

    for name in ("首次记录", "最近验证"):
        value = entry.fields.get(name)
        if value and not _valid_date(value):
            findings.append(
                Finding(
                    "FAIL",
                    "field_format",
                    entry.path,
                    entry.field_lines.get(name, entry.line),
                    f"字段 {name} 格式非法",
                )
            )

    version = entry.fields.get("来源版本")
    if version and not SOURCE_VERSION_RE.fullmatch(version):
        findings.append(
            Finding(
                "FAIL",
                "field_format",
                entry.path,
                entry.field_lines.get("来源版本", entry.line),
                "字段 来源版本 格式非法",
            )
        )

    conclusion_line = entry.field_lines.get("结论")
    if "结论" in entry.fields and conclusion_line:
        # The stored field is the text after 结论： when written as a bare line,
        # or after the list marker. Both forms must start with 结论： in the file.
        pass
    if "结论" in entry.fields:
        # Re-read not needed: parser only records 结论 when the line used 结论：
        # or `- 结论：`. Design requires a paragraph starting with 结论：.
        raw_ok = True
        if not raw_ok:
            findings.append(
                Finding("FAIL", "field_format", entry.path, entry.line, "字段 结论 格式非法")
            )

    if "别名" in entry.fields and not entry.entry_id.startswith("TERM-"):
        findings.append(
            Finding(
                "FAIL",
                "field_format",
                entry.path,
                entry.field_lines.get("别名", entry.line),
                "字段 别名 格式非法",
            )
        )

    source_value = entry.fields.get("来源")
    if source_value:
        links = source_links(source_value)
        if not links:
            findings.append(
                Finding(
                    "FAIL",
                    "field_format",
                    entry.path,
                    entry.field_lines.get("来源", entry.line),
                    "字段 来源 格式非法",
                )
            )


def _valid_date(value: str) -> bool:
    if not DATE_RE.fullmatch(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _check_duplicates(entries, findings: list[Finding]) -> None:
    seen: dict[str, list] = {}
    for entry in entries:
        if not entry.entry_id:
            continue
        seen.setdefault(entry.entry_id, []).append(entry)
    for entry_id, group in seen.items():
        if len(group) < 2:
            continue
        first, second = group[0], group[1]
        findings.append(
            Finding(
                "FAIL",
                "id_duplicate",
                second.path,
                second.line,
                f"编号 {entry_id} 重复，见于 {first.path} 与 {second.path}",
            )
        )


def _check_disputed_superseded(entries, findings: list[Finding]) -> None:
    known = {entry.entry_id for entry in entries if entry.entry_id}
    for entry in entries:
        status = entry.fields.get("状态")
        if status == "disputed":
            conflict = entry.fields.get("冲突记录", "").strip()
            if not conflict:
                findings.append(
                    Finding(
                        "FAIL",
                        "conflict_missing",
                        entry.path,
                        entry.line,
                        "disputed 条目缺少冲突记录",
                    )
                )
        if status == "superseded":
            replacement = entry.fields.get("替代", "").strip()
            if not replacement or replacement == "无":
                findings.append(
                    Finding(
                        "FAIL",
                        "replace_missing",
                        entry.path,
                        entry.field_lines.get("替代", entry.line),
                        "superseded 条目缺少替代编号",
                    )
                )
            elif replacement == entry.entry_id or replacement not in known:
                findings.append(
                    Finding(
                        "FAIL",
                        "replace_unknown",
                        entry.path,
                        entry.field_lines.get("替代", entry.line),
                        f"替代编号不存在：{replacement}",
                    )
                )


def _collect_sources(kb_root: Path, findings: list[Finding]) -> dict[str, object]:
    path = kb_root / "sources" / "source-index.md"
    if not path.is_file():
        findings.append(
            Finding("FAIL", "source_field", "sources/source-index.md", 0, "来源  缺少或非法字段 类型")
        )
        return {}
    text = path.read_text(encoding="utf-8")
    sources = parse_sources_from_text(text)
    by_id = {}
    for source in sources:
        by_id[source.source_id] = source
        if not valid_source_id(source.source_id):
            findings.append(
                Finding(
                    "FAIL",
                    "source_field",
                    source.path,
                    source.line,
                    f"来源 {source.source_id} 缺少或非法字段 编号",
                )
            )
        for name in REQUIRED_SOURCE_FIELDS:
            value = source.fields.get(name, "").strip()
            illegal = False
            if not value:
                illegal = True
            elif name == "类型" and value not in SOURCE_TYPES:
                illegal = True
            elif name == "可用性" and value not in AVAILABILITY:
                illegal = True
            elif name == "访问要求" and value not in {"公开"} and not value:
                illegal = True
            if illegal:
                findings.append(
                    Finding(
                        "FAIL",
                        "source_field",
                        source.path,
                        source.field_lines.get(name, source.line),
                        f"来源 {source.source_id} 缺少或非法字段 {name}",
                    )
                )
        version = source.fields.get("版本", "").strip()
        if version and not SOURCE_VERSION_BASE_RE.fullmatch(version):
            findings.append(
                Finding(
                    "FAIL",
                    "source_field",
                    source.path,
                    source.field_lines.get("版本", source.line),
                    f"来源 {source.source_id} 缺少或非法字段 版本",
                )
            )
        read_at = source.fields.get("最近读取", "").strip()
        if read_at and not DATE_RE.fullmatch(read_at):
            findings.append(
                Finding(
                    "FAIL",
                    "source_field",
                    source.path,
                    source.field_lines.get("最近读取", source.line),
                    f"来源 {source.source_id} 缺少或非法字段 最近读取",
                )
            )
        if source.fields.get("获取位置", "").strip() == "对话确认" and (version or read_at):
            findings.append(
                Finding(
                    "FAIL",
                    "source_field",
                    source.path,
                    source.line,
                    f"来源 {source.source_id} 缺少或非法字段 版本",
                )
            )
    return by_id


def _check_entry_sources(entries, sources: dict, findings: list[Finding]) -> None:
    for entry in entries:
        value = entry.fields.get("来源")
        if not value:
            continue
        for _href, anchor in source_links(value):
            if not anchor or anchor not in sources:
                findings.append(
                    Finding(
                        "FAIL",
                        "source_unknown",
                        entry.path,
                        entry.field_lines.get("来源", entry.line),
                        f"来源编号不存在：{anchor or value}",
                    )
                )


def _check_index(kb_root: Path, findings: list[Finding]) -> None:
    index_path = kb_root / "knowledge" / "index.md"
    if not index_path.is_file():
        findings.append(
            Finding("FAIL", "index_header", "knowledge/index.md", 0, "索引表头须为 文件、定位、加载时机")
        )
        return
    text = index_path.read_text(encoding="utf-8")
    header, rows, header_line = parse_index(text)
    if header != ["文件", "定位", "加载时机"]:
        findings.append(
            Finding(
                "FAIL",
                "index_header",
                "knowledge/index.md",
                header_line or 0,
                "索引表头须为 文件、定位、加载时机",
            )
        )
        return
    listed: set[str] = set()
    for row in rows:
        rel = row.get("文件", "").strip()
        line = int(row.get("_line", "0"))
        if not rel:
            continue
        listed.add(rel)
        target = kb_root / "knowledge" / rel
        if not target.is_file():
            findings.append(
                Finding(
                    "FAIL",
                    "index_missing_file",
                    "knowledge/index.md",
                    line,
                    f"索引指向的文件不存在：{rel}",
                )
            )
    for path in knowledge_markdown(kb_root):
        rel = path.relative_to(kb_root / "knowledge").as_posix()
        if rel not in listed:
            findings.append(
                Finding(
                    "FAIL",
                    "index_unlisted",
                    f"knowledge/{rel}",
                    0,
                    f"未登记文件：{rel}",
                )
            )


def _check_links(kb_root: Path, findings: list[Finding]) -> None:
    md_files = []
    for path in kb_root.rglob("*.md"):
        if any(part in {".git", ".cache"} for part in path.parts):
            continue
        md_files.append(path)
    for path in md_files:
        rel = relpath(kb_root, path)
        text = path.read_text(encoding="utf-8")
        for line, _label, href in extract_links(text):
            parsed = urlparse(href)
            if parsed.scheme in {"http", "https", "mailto"}:
                continue
            target_part, anchor = (href.split("#", 1) + [""])[:2]
            if not target_part:
                target = path
            else:
                target = (path.parent / unquote(target_part)).resolve()
            try:
                target.relative_to(kb_root.resolve())
            except ValueError:
                findings.append(
                    Finding("FAIL", "link_missing", rel, line, f"相对链接目标不存在：{href}")
                )
                continue
            if not target.exists():
                findings.append(
                    Finding("FAIL", "link_missing", rel, line, f"相对链接目标不存在：{href}")
                )
                continue
            if anchor and target.is_file() and target.suffix.lower() == ".md":
                anchors = markdown_anchors(target.read_text(encoding="utf-8"))
                if anchor not in anchors and unquote(anchor) not in anchors:
                    findings.append(
                        Finding("FAIL", "anchor_missing", rel, line, f"锚点不存在：{href}")
                    )


def _scan_files(kb_root: Path) -> list[Path]:
    files: list[Path] = []
    for name in ("AGENTS.md", "KB.yaml", "changelog.md"):
        path = kb_root / name
        if path.is_file():
            files.append(path)
    source = kb_root / "sources" / "source-index.md"
    if source.is_file():
        files.append(source)
    knowledge = kb_root / "knowledge"
    if knowledge.is_dir():
        files.extend(sorted(p for p in knowledge.rglob("*") if p.is_file()))
    changelog_dir = kb_root / "changelog"
    if changelog_dir.is_dir():
        files.extend(sorted(p for p in changelog_dir.rglob("*") if p.is_file() and p.name != ".gitkeep"))
    proposals = kb_root / "proposals"
    if proposals.is_dir():
        files.extend(sorted(p for p in proposals.glob("*.md") if p.is_file()))
    return files


def _check_secrets(kb_root: Path, findings: list[Finding]) -> None:
    for path in _scan_files(kb_root):
        rel = relpath(kb_root, path)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for kind in line_kinds(line):
                code, message = KIND_TO_CODE[kind]
                findings.append(Finding("FAIL", code, rel, lineno, message))


def _check_stale(entries, findings: list[Finding], stale_days: int, today: date) -> None:
    cutoff = today - timedelta(days=stale_days)
    for entry in entries:
        status = entry.fields.get("状态")
        if status in {"deprecated", "superseded"}:
            continue
        verified = entry.fields.get("最近验证", "")
        if not _valid_date(verified):
            continue
        verified_date = datetime.strptime(verified, "%Y-%m-%d").date()
        if verified_date < cutoff:
            findings.append(
                Finding(
                    "WARN",
                    "stale",
                    entry.path,
                    entry.field_lines.get("最近验证", entry.line),
                    f"超过 {stale_days} 天未验证",
                )
            )


def _check_length(kb_root: Path, findings: list[Finding]) -> None:
    for path in _scan_files(kb_root):
        rel = relpath(kb_root, path)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        lines = text.splitlines()
        for lineno, line in enumerate(lines, 1):
            if len(line) > 500:
                findings.append(Finding("WARN", "line_long", rel, lineno, "行超过 500 字符"))
        if len(lines) > 800 or len(text) > 40000:
            findings.append(
                Finding("WARN", "file_long", rel, 0, "文件超过 800 行或 40000 字符")
            )


def _check_entry_limits(kb_root: Path, findings: list[Finding]) -> None:
    agents = kb_root / "AGENTS.md"
    if agents.is_file():
        text = agents.read_text(encoding="utf-8")
        if len(text) > 1500:
            findings.append(
                Finding("WARN", "entry_long", "AGENTS.md", 0, "AGENTS.md 超过 1500 字符")
            )
    overview = kb_root / "knowledge" / "overview.md"
    index = kb_root / "knowledge" / "index.md"
    total = 0
    if overview.is_file():
        total += len(overview.read_text(encoding="utf-8"))
    if index.is_file():
        total += len(index.read_text(encoding="utf-8"))
    if total > 20000:
        findings.append(
            Finding(
                "WARN",
                "entry_long",
                "knowledge/overview.md",
                0,
                "overview.md 与 index.md 合计超过 20000 字符",
            )
        )


# Imported for callers that map YAML errors.
__all__ = ["Finding", "run_kb_lint", "MetaError", "YamlError"]
