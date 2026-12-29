"""Secret, local-path and credentialed-URL patterns shared by lint and scan_secrets."""

from __future__ import annotations

import re

PATH_RE = re.compile(r'(^|[\s"\'(])(/Users/|/home/|/root/|[A-Za-z]:\\|file://)', re.IGNORECASE)
CRED_ASSIGN_RE = re.compile(
    r"(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*\S+", re.IGNORECASE
)
CRED_KEY_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", re.IGNORECASE)
CRED_TOKEN_RE = re.compile(r"\b(ghp_|xox[baprs]-|AKIA)[A-Za-z0-9]", re.IGNORECASE)
CRED_URL_RE = re.compile(r"https?://[^/\s]+:[^/\s]+@", re.IGNORECASE)
CRED_QUERY_RE = re.compile(r"(access_token=|token=|password=|secret=)", re.IGNORECASE)


def line_kinds(line: str) -> list[str]:
    """Return the kinds of sensitive content found on one line."""
    kinds: list[str] = []
    if CRED_ASSIGN_RE.search(line) or CRED_KEY_RE.search(line) or CRED_TOKEN_RE.search(line):
        kinds.append("cred")
    if CRED_URL_RE.search(line) or (
        ("?" in line or "&" in line) and CRED_QUERY_RE.search(line)
    ):
        kinds.append("cred-url")
    if PATH_RE.search(line):
        kinds.append("path")
    return kinds


def scan_text(text: str) -> list[tuple[int, str, str]]:
    """Return (line, kind, excerpt) for every hit."""
    hits: list[tuple[int, str, str]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for kind in line_kinds(line):
            hits.append((lineno, kind, line.strip()[:80]))
    return hits
