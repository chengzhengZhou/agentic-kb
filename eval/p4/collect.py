#!/usr/bin/env python3
"""Turn one CodeBuddy stream-json session into a P0 record (see eval/p0/collect.md).

Reads only the saved stream and the session pin file. It does not call the host.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ENTRY_ID = re.compile(r"\b[A-Z]+-CANTEEN-\d{3}\b")
CAT_PATH = re.compile(r"--cat\s+(\"[^\"]+\"|'[^']+'|\S+)")
QUERY = re.compile(r"--query\s+(\"[^\"]+\"|'[^']+'|\S+)")
KNOWLEDGE_FILE = re.compile(r"knowledge/[A-Za-z0-9_./-]+\.md$")


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _text_of(content: object) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for item in content:
        if isinstance(item, dict):
            if item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            elif item.get("type") in {"tool_result", "tool_use"}:
                parts.append(json.dumps(item, ensure_ascii=False))
    return "\n".join(parts)


def collect(stream: Path, pin: Path | None) -> dict:
    reads: list[str] = []
    queries: list[str] = []
    seen: list[str] = []
    asked_user = False
    final_text = ""
    tool_outputs: list[str] = []
    for line in stream.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    name = block.get("name")
                    if name == "AskUserQuestion":
                        asked_user = True
                    if name == "Skill" and "kb-query" in json.dumps(block.get("input", {})):
                        queries.append("<skill kb-query>")
                    blob = json.dumps(block.get("input", {}), ensure_ascii=False)
                    for path in CAT_PATH.findall(blob):
                        reads.append(_unquote(path))
                    for query in QUERY.findall(blob):
                        queries.append(_unquote(query))
                    if name == "Read":
                        path = str(block.get("input", {}).get("file_path", ""))
                        if KNOWLEDGE_FILE.search(path):
                            reads.append(path)
                elif block.get("type") == "text":
                    final_text += str(block.get("text", "")) + "\n"
        elif kind == "user":
            output = _text_of(event.get("message", {}).get("content"))
            tool_outputs.append(output)
        elif kind == "result":
            result = event.get("result")
            if isinstance(result, str) and result.strip():
                final_text = result
    for blob in tool_outputs:
        for path in CAT_PATH.findall(blob):
            reads.append(_unquote(path))
    ordered: list[str] = []
    for path in reads:
        if path not in ordered:
            ordered.append(path)
    ordered_queries: list[str] = []
    for query in queries:
        if query not in ordered_queries:
            ordered_queries.append(query)
    knowledge_reads = [path for path in ordered if "knowledge/" in path]
    blob = "\n".join(tool_outputs) + "\n" + final_text
    for entry in ENTRY_ID.findall(blob):
        if entry not in seen:
            seen.append(entry)
    pinned = ""
    if pin and pin.is_file():
        try:
            data = json.loads(pin.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                pinned = str(data.get("pinned_commit") or "")
        except (OSError, json.JSONDecodeError):
            pinned = ""
    return {
        "reads": knowledge_reads,
        "search_queries": ordered_queries,
        "seen_ids": seen,
        "answer": final_text.strip(),
        "asked_user": asked_user,
        "pinned_commit": pinned,
        "queried": bool(knowledge_reads) or bool(ordered_queries),
        "cited_ids": [entry for entry in ENTRY_ID.findall(final_text)],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--stream", required=True)
    parser.add_argument("--pin")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    record = collect(Path(args.stream), Path(args.pin) if args.pin else None)
    record = {"id": args.id, **record}
    Path(args.out).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sys.stdout.write(f"{args.id}: queried={record['queried']} seen={len(record['seen_ids'])} cited={len(record['cited_ids'])} pinned={record['pinned_commit'][:12]}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
