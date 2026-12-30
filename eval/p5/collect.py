#!/usr/bin/env python3
"""Turn one Cursor stream-json session into a P0 record (see eval/p0/collect.md).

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
ASK_KEYS = ("askQuestionToolCall", "AskQuestion", "askQuestion")


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _success(result: object) -> dict:
    if isinstance(result, dict) and isinstance(result.get("success"), dict):
        return result["success"]
    return {}


def collect(stream: Path, pin: Path | None) -> dict:
    reads: list[str] = []
    queries: list[str] = []
    seen: list[str] = []
    asked_user = False
    final_text = ""
    tool_outputs: list[str] = []
    session_id = ""
    for line in stream.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            session_id = str(event.get("session_id") or session_id)
        elif kind == "assistant":
            content = event.get("message", {}).get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        final_text += str(block.get("text", "")) + "\n"
        elif kind == "tool_call":
            tool = event.get("tool_call") or {}
            if any(key in tool for key in ASK_KEYS):
                asked_user = True
            shell = tool.get("shellToolCall")
            if isinstance(shell, dict):
                command = str((shell.get("args") or {}).get("command", ""))
                for path in CAT_PATH.findall(command):
                    reads.append(_unquote(path))
                for query in QUERY.findall(command):
                    queries.append(_unquote(query))
                if event.get("subtype") == "completed":
                    success = _success(shell.get("result"))
                    tool_outputs.append(str(success.get("stdout") or ""))
                    tool_outputs.append(str(success.get("stderr") or ""))
            read_call = tool.get("readToolCall")
            if isinstance(read_call, dict):
                path = str((read_call.get("args") or {}).get("path", ""))
                if KNOWLEDGE_FILE.search(path):
                    reads.append(path)
                if event.get("subtype") == "completed":
                    success = _success(read_call.get("result"))
                    tool_outputs.append(str(success.get("content") or ""))
        elif kind == "result":
            result = event.get("result")
            if isinstance(result, str) and result.strip():
                final_text = result
            session_id = str(event.get("session_id") or session_id)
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
        "session_id": session_id,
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
    sys.stdout.write(
        f"{args.id}: queried={record['queried']} seen={len(record['seen_ids'])} "
        f"cited={len(record['cited_ids'])} pinned={record['pinned_commit'][:12]}\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
