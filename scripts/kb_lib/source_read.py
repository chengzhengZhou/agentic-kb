"""Read a document-channel source, normalize it, snapshot it and compare versions (P1 design, section 2)."""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import shutil
import subprocess
import unicodedata
from datetime import date
from pathlib import Path

from .entries import parse_sources_from_text
from .kb_meta import redact_secrets

TEXT_EXTENSIONS = {".md", ".txt", ".csv", ".json"}
ACCESS_ERROR_CODES = {"131006", "131012", "131013", "131014"}
ACCESS_FIXES = {
    "requires_access": "请文档所有者开通阅读权限，不切换身份重试",
    "missing_scope": "本机登录身份缺少所需授权范围，请使用者执行 lark-cli auth login 补授权限后重试",
}
LARK_TIMEOUT_SECONDS = 120
WIKI_UNSUPPORTED = {"bitable", "mindnote", "slides", "file"}


class ReadError(RuntimeError):
    """A source could not be read. reason maps to the P1 design 2.5 table."""

    def __init__(self, reason: str, detail: str = "", fix: str = "") -> None:
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail
        self.fix = fix


class SourceNotFound(ValueError):
    """The source id is not registered or is not a document channel."""


def snapshot_dir(kb_root: Path) -> Path:
    return kb_root / ".cache" / "sources"


def find_source(kb_root: Path, source_id: str):
    path = kb_root / "sources" / "source-index.md"
    if not path.is_file():
        raise SourceNotFound("来源索引不存在")
    for source in parse_sources_from_text(path.read_text(encoding="utf-8")):
        if source.source_id == source_id:
            return source
    raise SourceNotFound(f"来源不存在：{source_id}")


def channel_of(source) -> str:
    kind = source.fields.get("类型", "").strip()
    location = source.fields.get("获取位置", "").strip()
    if kind == "妙记":
        return "minutes"
    if kind == "表格":
        return "sheets"
    if kind == "文档":
        if location.startswith("本地文件 "):
            return "file"
        if "/wiki/" in location:
            return "wiki"
        if location.startswith("http://") or location.startswith("https://"):
            return "docx"
        return "file"
    raise SourceNotFound(f"来源不是文档通道：{source.source_id}")


def read_source(kb_root: Path, source_id: str, fixture_dir: Path | None = None, today: date | None = None) -> dict:
    source = find_source(kb_root, source_id)
    channel = channel_of(source)
    location = source.fields.get("获取位置", "").strip()

    if fixture_dir is not None:
        fixture = fixture_dir / f"{source_id}.json"
        if fixture.is_file():
            data = json.loads(fixture.read_text(encoding="utf-8"))
            text = normalize_text(str(data["text"]))
            version = str(data.get("version") or "") or _version_and_text(text)[0]
        else:
            version, text = _read_remote(channel, location, source, kb_root)
    else:
        version, text = _read_remote(channel, location, source, kb_root)

    read_at = (today or date.today()).isoformat()
    target = snapshot_dir(kb_root)
    target.mkdir(parents=True, exist_ok=True)
    text_path = target / f"{source_id}.txt"
    meta_path = target / f"{source_id}.json"
    diff_path = target / f"{source_id}.diff"

    previous_version = None
    if meta_path.is_file():
        try:
            previous_version = str(json.loads(meta_path.read_text(encoding="utf-8")).get("version") or "") or None
        except (OSError, json.JSONDecodeError):
            previous_version = None
    previous_text = text_path.read_text(encoding="utf-8") if (previous_version and text_path.is_file()) else None

    changed = None
    diff_lines: list[str] = []
    if previous_version is not None:
        changed = previous_version != version
        if changed and previous_text is not None:
            diff_lines = list(
                difflib.unified_diff(
                    previous_text.splitlines(),
                    text.splitlines(),
                    fromfile=f"{source_id} {previous_version}",
                    tofile=f"{source_id} {version}",
                    lineterm="",
                    n=2,
                )
            )
    text_path.write_text(text, encoding="utf-8")
    meta_path.write_text(
        json.dumps({"schema": 1, "version": version, "read_at": read_at}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    if diff_lines:
        diff_path.write_text("\n".join(diff_lines) + "\n", encoding="utf-8")
    elif diff_path.exists():
        diff_path.unlink()

    registered = source.fields.get("版本", "").strip() or None
    return {
        "ok": True,
        "source": source_id,
        "type": source.fields.get("类型", "").strip(),
        "channel": channel,
        "version": version,
        "registered_version": registered,
        "previous_version": previous_version,
        "changed": changed,
        "read_at": read_at,
        "chars": len(text),
        "lines": len(text.splitlines()),
        "text_path": f".cache/sources/{source_id}.txt",
        "diff_path": f".cache/sources/{source_id}.diff" if diff_lines else None,
    }


def _read_remote(channel: str, location: str, source, kb_root: Path) -> tuple[str, str]:
    if channel == "file":
        return _read_file(location, kb_root)
    if channel == "docx":
        document = _lark(["docs", "+fetch", "--doc", location, "--doc-format", "markdown", "--as", "user", "--format", "json"])["document"]
        return f"revision {int(document['revision_id'])}", str(document["content"])
    if channel == "wiki":
        node = _lark(["wiki", "+node-get", "--node-token", location, "--as", "user", "--format", "json"])
        obj_type = str(node.get("obj_type", ""))
        obj_token = str(node.get("obj_token", ""))
        if obj_type == "docx":
            document = _lark(
                ["docs", "+fetch", "--doc", obj_token, "--doc-format", "markdown", "--as", "user", "--format", "json"]
            )["document"]
            return f"revision {int(document['revision_id'])}", str(document["content"])
        if obj_type == "sheet":
            return _read_sheet(obj_token, source)
        raise ReadError("unsupported_object", f"wiki 节点的对象类型 {obj_type or '未知'} 在 P1 不支持", "改用文档或表格节点")
    if channel == "sheets":
        _lark(["sheets", "+workbook-info", "--url", location, "--as", "user", "--format", "json"])
        return _read_sheet(location, source)
    if channel == "minutes":
        token = location.rstrip("/").rsplit("/", 1)[-1]
        data = _lark(
            [
                "minutes", "+detail", "--minute-tokens", token,
                "--summary", "--todo", "--chapter", "--keyword", "--as", "user", "--format", "json",
            ]
        )
        minutes = data.get("minutes") or []
        if not minutes:
            raise ReadError("lark_failed", "妙记没有返回内容")
        return _version_and_text(normalize_minutes(minutes[0]))
    raise ReadError("unsupported_object", f"未知通道：{channel}")


def _read_sheet(locator: str, source) -> tuple[str, str]:
    scope = source.fields.get("范围", "").strip()
    args = ["sheets", "+csv-get", "--spreadsheet-token" if not locator.startswith("http") else "--url", locator]
    sheet_name, _, cell_range = scope.partition("!")
    if sheet_name:
        args += ["--sheet-name", sheet_name]
    if cell_range:
        args += ["--range", cell_range]
    args += ["--include-row-prefix=false", "--as", "user", "--format", "json"]
    data = _lark(args)
    return _version_and_text(normalize_csv(str(data.get("annotated_csv", ""))))


def _read_file(location: str, kb_root: Path) -> tuple[str, str]:
    if location.startswith("本地文件 "):
        raw = os.environ.get("KB_SOURCE_PATH", "").strip()
        if not raw:
            raise SourceNotFound("本地文件需要用环境变量 KB_SOURCE_PATH 给出路径")
        path = Path(raw).expanduser()
    else:
        path = kb_root / location
    if not path.is_file():
        raise ReadError("file_missing", "本地文件不存在")
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        raise ReadError("unsupported_file", f"文件类型 {path.suffix} 不是纯文本", "先转成 md、txt、csv 或 json 再入库")
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ReadError("unsupported_file", "文件不是 UTF-8 文本", "先转成 UTF-8 的纯文本再入库") from None
    return _version_and_text(normalize_text(text))


def _version_and_text(text: str) -> tuple[str, str]:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return f"sha256 {digest}", text


def _lark(args: list[str]) -> dict:
    binary = shutil.which("lark-cli")
    if not binary:
        raise ReadError("lark_missing", "未检测到 lark-cli", "安装并登录 lark-cli 后再使用飞书通道")
    try:
        proc = subprocess.run(
            [binary, *args],
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=LARK_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ReadError("lark_failed", f"lark-cli 未能完成：{exc.__class__.__name__}") from exc
    try:
        data = json.loads(proc.stdout or proc.stderr)
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        raise ReadError("lark_failed", redact_secrets((proc.stderr or proc.stdout or "lark-cli 失败").strip()[:200]))
    if data.get("ok") is True:
        payload = data.get("data")
        return payload if isinstance(payload, dict) else {}
    error = data.get("error") if isinstance(data.get("error"), dict) else {}
    code = str(error.get("code") or "")
    subtype = str(error.get("subtype") or "")
    detail = redact_secrets((str(error.get("message") or "") or proc.stderr.strip() or "没有访问权限")[:200])
    if code in ACCESS_ERROR_CODES or subtype in {"missing_scope", "access_denied", "permission_denied"} or error.get("type") == "authorization":
        kind = "missing_scope" if "scope" in detail.lower() else "requires_access"
        raise ReadError("requires_access", detail, ACCESS_FIXES[kind])
    raise ReadError("lark_failed", redact_secrets(str(error.get("message") or proc.stderr.strip() or "lark-cli 失败")[:200]))


def normalize_text(text: str) -> str:
    value = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in value.split("\n")]
    result: list[str] = []
    for line in lines:
        if line == "" and result and result[-1] == "":
            continue
        result.append(line)
    while result and result[0] == "":
        result.pop(0)
    while result and result[-1] == "":
        result.pop()
    return "\n".join(result) + "\n"


def normalize_csv(text: str) -> str:
    rows: list[str] = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split(",")]
        if all(cell == "" for cell in cells):
            continue
        rows.append(",".join(cells))
    return normalize_text("\n".join(rows))


def normalize_minutes(minute: dict) -> str:
    artifacts = minute.get("artifacts") if isinstance(minute.get("artifacts"), dict) else {}
    parts = [f"title: {minute.get('title', '')}", f"summary: {artifacts.get('summary', '')}"]
    for key in ("todos", "chapters", "keywords"):
        items = artifacts.get(key)
        parts.append(f"{key}:")
        if isinstance(items, list):
            for item in items:
                parts.append(f"- {_plain(item)}")
    return normalize_text("\n".join(parts))


def _plain(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


__all__ = ["ReadError", "SourceNotFound", "read_source", "snapshot_dir", "channel_of", "normalize_text"]
