"""Restricted YAML subset for KB.yaml and .kb.yaml."""

from __future__ import annotations

import re
from typing import Any


class YamlError(ValueError):
    """Raised when the restricted YAML subset cannot be parsed."""


_ANCHOR = re.compile(r"(^|[\s\[,])[&*][A-Za-z0-9_-]+")
_TAG = re.compile(r"(^|[\s\[,])!")
_BLOCK = re.compile(r":\s*[|>][-+]?\s*(#.*)?$")
_FLOW_MAP = re.compile(r"\{")


def load_yaml(text: str) -> Any:
    if text.startswith("\ufeff"):
        text = text[1:]
    _reject_forbidden(text)
    lines = _prepare_lines(text)
    if not lines:
        return {}
    value, index = _parse_block(lines, 0, lines[0][0])
    if index != len(lines):
        raise YamlError(f"无法解析第 {lines[index][2]} 行")
    return value


def load_yaml_file(path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise YamlError(f"无法读取 {path}: {exc}") from exc
    return load_yaml(text)


def _reject_forbidden(text: str) -> None:
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = _strip_comment(raw).rstrip()
        if not stripped.strip():
            continue
        if _FLOW_MAP.search(stripped):
            raise YamlError(f"第 {lineno} 行禁止流式映射")
        if _BLOCK.search(stripped):
            raise YamlError(f"第 {lineno} 行禁止多行标量")
        if _TAG.search(stripped):
            raise YamlError(f"第 {lineno} 行禁止标签")
        if _ANCHOR.search(stripped):
            raise YamlError(f"第 {lineno} 行禁止锚点")


def _prepare_lines(text: str) -> list[tuple[int, str, int]]:
    prepared: list[tuple[int, str, int]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        if "\t" in raw[: len(raw) - len(raw.lstrip(" \t"))]:
            raise YamlError(f"第 {lineno} 行缩进不能使用制表符")
        content = _strip_comment(raw).rstrip()
        if not content.strip():
            continue
        indent = len(content) - len(content.lstrip(" "))
        if indent % 2 != 0:
            raise YamlError(f"第 {lineno} 行须使用 2 空格缩进")
        prepared.append((indent, content.lstrip(" "), lineno))
    return prepared


def _strip_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if in_double:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
            continue
        if in_single:
            if ch == "'":
                in_single = False
            continue
        if ch == '"':
            in_double = True
        elif ch == "'":
            in_single = True
        elif ch == "#" and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def _parse_block(lines: list[tuple[int, str, int]], index: int, indent: int) -> tuple[Any, int]:
    if index >= len(lines):
        return {}, index
    current_indent, content, _lineno = lines[index]
    if current_indent != indent:
        raise YamlError(f"第 {lines[index][2]} 行缩进不正确")
    if content.startswith("- "):
        return _parse_list(lines, index, indent)
    return _parse_map(lines, index, indent)


def _parse_map(lines: list[tuple[int, str, int]], index: int, indent: int) -> tuple[dict, int]:
    result: dict[str, Any] = {}
    while index < len(lines):
        current_indent, content, lineno = lines[index]
        if current_indent < indent:
            break
        if current_indent > indent:
            raise YamlError(f"第 {lineno} 行缩进不正确")
        if content.startswith("- "):
            raise YamlError(f"第 {lineno} 行映射中不能直接写列表项")
        key, sep, rest = content.partition(":")
        if not sep:
            raise YamlError(f"第 {lineno} 行缺少冒号")
        key = key.strip()
        if not key:
            raise YamlError(f"第 {lineno} 行键为空")
        if key in result:
            raise YamlError(f"第 {lineno} 行键重复：{key}")
        rest = rest.strip()
        index += 1
        if rest:
            result[key] = _parse_scalar_or_inline(rest, lineno)
            continue
        if index < len(lines) and lines[index][0] > indent:
            child_indent = lines[index][0]
            if child_indent != indent + 2:
                raise YamlError(f"第 {lines[index][2]} 行须比父级多缩进 2 空格")
            value, index = _parse_block(lines, index, child_indent)
            result[key] = value
        else:
            result[key] = None
    return result, index


def _parse_list(lines: list[tuple[int, str, int]], index: int, indent: int) -> tuple[list, int]:
    result: list[Any] = []
    while index < len(lines):
        current_indent, content, lineno = lines[index]
        if current_indent < indent:
            break
        if current_indent > indent:
            raise YamlError(f"第 {lineno} 行缩进不正确")
        if not content.startswith("- "):
            break
        item = content[2:].strip()
        index += 1
        if not item:
            if index < len(lines) and lines[index][0] > indent:
                child_indent = lines[index][0]
                if child_indent != indent + 2:
                    raise YamlError(f"第 {lines[index][2]} 行须比父级多缩进 2 空格")
                value, index = _parse_block(lines, index, child_indent)
                result.append(value)
            else:
                result.append(None)
            continue
        if ":" in item and not item.startswith("[") and not _looks_quoted(item):
            key, sep, rest = item.partition(":")
            if sep and key.strip() and not key.strip().startswith("http"):
                mapping: dict[str, Any] = {}
                rest = rest.strip()
                if rest:
                    mapping[key.strip()] = _parse_scalar_or_inline(rest, lineno)
                elif index < len(lines) and lines[index][0] > indent:
                    child_indent = lines[index][0]
                    value, index = _parse_block(lines, index, child_indent)
                    mapping[key.strip()] = value
                else:
                    mapping[key.strip()] = None
                if index < len(lines) and lines[index][0] == indent + 2 and not lines[index][1].startswith("- "):
                    extra, index = _parse_map(lines, index, indent + 2)
                    overlap = set(mapping) & set(extra)
                    if overlap:
                        raise YamlError(f"第 {lineno} 行键重复：{sorted(overlap)[0]}")
                    mapping.update(extra)
                result.append(mapping)
                continue
        result.append(_parse_scalar_or_inline(item, lineno))
        if index < len(lines) and lines[index][0] > indent:
            raise YamlError(f"第 {lines[index][2]} 行列表项后出现多余缩进")
    return result, index


def _looks_quoted(text: str) -> bool:
    return (text.startswith('"') and text.endswith('"')) or (
        text.startswith("'") and text.endswith("'")
    )


def _parse_scalar_or_inline(text: str, lineno: int) -> Any:
    if text.startswith("["):
        return _parse_inline_list(text, lineno)
    return _parse_scalar(text, lineno)


def _parse_inline_list(text: str, lineno: int) -> list[Any]:
    if not text.endswith("]"):
        raise YamlError(f"第 {lineno} 行单行列表未闭合")
    inner = text[1:-1].strip()
    if not inner:
        return []
    if "[" in inner or "]" in inner or "{" in inner:
        raise YamlError(f"第 {lineno} 行单行列表只允许标量")
    items = []
    for part in _split_inline(inner):
        items.append(_parse_scalar(part.strip(), lineno))
    return items


def _split_inline(text: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    for ch in text:
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
        elif ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
        elif ch == "," and not in_single and not in_double:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return parts


def _parse_scalar(text: str, lineno: int) -> Any:
    if text in ("", "~", "null", "Null", "NULL"):
        return None
    if text in ("true", "True", "TRUE"):
        return True
    if text in ("false", "False", "FALSE"):
        return False
    if _looks_quoted(text):
        return text[1:-1]
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if text.startswith("{") or text.endswith("}"):
        raise YamlError(f"第 {lineno} 行禁止流式映射")
    return text
