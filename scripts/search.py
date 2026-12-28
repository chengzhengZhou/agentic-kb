#!/usr/bin/env python3
"""Keyword search over entry ids, titles, and term aliases."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, bootstrap, emit_json, usage  # noqa: E402
from kb_lib.entries import knowledge_markdown, parse_entries_from_text, relpath  # noqa: E402
from kb_lib.gitops import GitError, commit_exists, is_git_repo, list_files, show_file  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--kb-root")
    parser.add_argument("--commit")
    parser.add_argument("--query")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.kb_root or args.query is None or args.query == "":
        usage("用法：search.py --kb-root <path> [--commit <sha>] --query <text> [--json]")

    kb_root = Path(args.kb_root).expanduser()
    if not kb_root.is_dir():
        sys.stderr.write("路径不可读\n")
        return EXIT_FAIL

    try:
        files = _load_files(kb_root, args.commit)
    except (OSError, GitError):
        sys.stderr.write("提交或路径不可读\n")
        return EXIT_FAIL

    needle = args.query.casefold()
    hits = []
    for rel, text in files:
        if rel in {"knowledge/overview.md", "knowledge/index.md"}:
            continue
        for entry in parse_entries_from_text(text, rel):
            haystacks = [entry.entry_id, entry.title]
            alias = entry.fields.get("别名", "")
            if alias:
                haystacks.append(alias)
            if any(needle in item.casefold() for item in haystacks if item):
                hits.append(
                    {
                        "id": entry.entry_id,
                        "title": entry.title,
                        "path": entry.path,
                        "status": entry.fields.get("状态", ""),
                        "confidence": entry.fields.get("置信度", ""),
                        "perspective": entry.fields.get("视角", ""),
                    }
                )

    if args.json:
        emit_json({"hits": hits})
    else:
        for hit in hits:
            sys.stdout.write(
                "\t".join(
                    [
                        hit["id"],
                        hit["title"],
                        hit["path"],
                        hit["status"],
                        hit["confidence"],
                        hit["perspective"],
                    ]
                )
                + "\n"
            )
    return EXIT_OK


def _load_files(kb_root: Path, commit: str | None) -> list[tuple[str, str]]:
    if commit:
        if not is_git_repo(kb_root) or not commit_exists(kb_root, commit):
            raise GitError("提交或路径不可读")
        files = []
        for rel in list_files(kb_root, commit, "knowledge"):
            if rel.endswith(".md"):
                files.append((rel, show_file(kb_root, commit, rel)))
        return files
    files = []
    for path in knowledge_markdown(kb_root):
        files.append((relpath(kb_root, path), path.read_text(encoding="utf-8")))
    return files


if __name__ == "__main__":
    raise SystemExit(main())
