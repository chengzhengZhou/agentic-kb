"""Entry identifiers and next-id allocation."""

from __future__ import annotations

import re

ENTRY_TYPES = (
    "TERM",
    "DOM",
    "RULE",
    "FLOW",
    "SYS",
    "DATA",
    "DECISION",
    "CONSTRAINT",
)
ID_RE = re.compile(
    r"^(TERM|DOM|RULE|FLOW|SYS|DATA|DECISION|CONSTRAINT)-([A-Z][A-Z0-9]{1,15})-([0-9]{3})$"
)
SHORT_NAME = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
SOURCE_ID = re.compile(r"^[a-z][a-z0-9-]{1,62}$")

TYPE_PREFIX_FOR_PATH = {
    "terms.md": "TERM",
}


def expected_prefix(relpath: str) -> str | None:
    path = relpath.replace("\\", "/")
    if path == "knowledge/terms.md":
        return "TERM"
    mapping = {
        "knowledge/domains/": "DOM",
        "knowledge/rules/": "RULE",
        "knowledge/flows/": "FLOW",
        "knowledge/systems/": "SYS",
        "knowledge/data/": "DATA",
        "knowledge/decisions/": "DECISION",
        "knowledge/constraints/": "CONSTRAINT",
    }
    for prefix, kind in mapping.items():
        if path.startswith(prefix) and path.endswith(".md"):
            return kind
    return None


def parse_id(value: str) -> tuple[str, str, int] | None:
    match = ID_RE.fullmatch(value)
    if not match:
        return None
    return match.group(1), match.group(2), int(match.group(3))


def format_id(kind: str, domain: str, number: int) -> str:
    return f"{kind}-{domain}-{number:03d}"
