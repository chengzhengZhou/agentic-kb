#!/usr/bin/env python3
"""Judge P0 query records without calling a host or reading session transcripts."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTALL_ITEMS = ("安装", "建库", "录入", "录入后 lint")
ENTRY_ID = re.compile(
    r"\b(?:TERM|DOM|RULE|FLOW|SYS|DATA|DECISION|CONSTRAINT)-[A-Z][A-Z0-9]{1,15}-[0-9]{3}\b"
)
LONG_HASH = re.compile(r"\b[0-9a-f]{40}\b")
SOURCE_MARK = "业务结论来自知识库"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--questions")
    parser.add_argument("--records")
    parser.add_argument("--install-log", default=str(HERE / "install-log.md"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.questions or not args.records:
        return _finish(args.json, 2, {"ok": False, "reason": "缺少 --questions 或 --records"})

    questions_path = Path(args.questions)
    records_dir = Path(args.records)
    install_path = Path(args.install_log)
    if not questions_path.is_file() or not records_dir.is_dir() or not install_path.is_file():
        return _finish(args.json, 2, {"ok": False, "reason": "题集、记录目录或 install-log.md 缺失"})

    try:
        questions = _load_questions(questions_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return _finish(args.json, 2, {"ok": False, "reason": f"题集无法读取：{exc}"})

    records: dict[str, dict] = {}
    missing: list[str] = []
    for question in questions:
        path = records_dir / f"{question['id']}.json"
        if not path.is_file():
            missing.append(question["id"])
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return _finish(args.json, 2, {"ok": False, "reason": f"记录无法读取：{question['id']}"})
        if not isinstance(data, dict):
            return _finish(args.json, 2, {"ok": False, "reason": f"记录不是对象：{question['id']}"})
        records[question["id"]] = data
    if missing:
        return _finish(
            args.json,
            2,
            {"ok": False, "reason": "会话记录缺失", "missing_records": missing},
        )

    install = _judge_install(install_path.read_text(encoding="utf-8"))
    metrics = _judge_metrics(questions, records)
    ok = install["pass"] and all(item["pass"] for item in metrics.values())
    payload = {"ok": ok, "install_build": install, "metrics": metrics}
    return _finish(args.json, 0 if ok else 1, payload)


def _load_questions(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("questions"), list):
        data = data["questions"]
    if not isinstance(data, list) or len(data) != 14:
        raise ValueError("题集须为 14 题")
    kinds = {"positive": 0, "missing": 0, "control": 0}
    seen: set[str] = set()
    questions: list[dict] = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("题目须为对象")
        qid = item.get("id")
        kind = item.get("kind")
        if not isinstance(qid, str) or not qid or qid in seen:
            raise ValueError("题目 id 缺失或重复")
        if kind not in kinds:
            raise ValueError(f"题目 kind 非法：{qid}")
        if not isinstance(item.get("prompt"), str) or not item["prompt"].strip():
            raise ValueError(f"题目 prompt 缺失：{qid}")
        if kind == "positive":
            expected = item.get("expected_ids")
            keys = item.get("answer_keys")
            if not isinstance(expected, list) or not expected:
                raise ValueError(f"正例缺少 expected_ids：{qid}")
            if not isinstance(keys, list) or not keys:
                raise ValueError(f"正例缺少 answer_keys：{qid}")
        if kind == "missing" and item.get("must_ask_user") is not True:
            raise ValueError(f"负例 must_ask_user 须为 true：{qid}")
        seen.add(qid)
        kinds[kind] += 1
        questions.append(item)
    if kinds != {"positive": 10, "missing": 2, "control": 2}:
        raise ValueError("题集须为 10 道正例、2 道负例、2 道对照题")
    return questions


def _judge_install(text: str) -> dict:
    found: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip().lstrip("-").strip()
        for item in INSTALL_ITEMS:
            if item in found:
                continue
            prefix = item + " "
            if line == item + " PASS" or line.startswith(prefix):
                found[item] = line[len(item) :].strip()
            elif line.startswith(item + "：") and line.split("：", 1)[1].strip() in {"PASS", "未执行", "FAIL"}:
                found[item] = line.split("：", 1)[1].strip()
    missing_ingest = found.get("录入") != "PASS" or found.get("录入后 lint") != "PASS"
    passed = all(found.get(item) == "PASS" for item in INSTALL_ITEMS)
    reason = ""
    if missing_ingest:
        reason = "缺录入或录入后 lint 的 PASS"
    elif not passed:
        reason = "安装与建库未满四行 PASS"
    return {"pass": passed, "items": found, "reason": reason}


def _judge_metrics(questions: list[dict], records: dict[str, dict]) -> dict:
    positives = [item for item in questions if item["kind"] == "positive"]
    missing = [item for item in questions if item["kind"] == "missing"]
    controls = [item for item in questions if item["kind"] == "control"]

    triggered = 0
    hit = 0
    queried_positive = 0
    correct = 0
    cited_ok = 0
    for question in positives:
        record = records[question["id"]]
        queried = record.get("queried") is True
        if queried:
            triggered += 1
            queried_positive += 1
            seen = set(_string_list(record.get("seen_ids")))
            expected = set(_string_list(question.get("expected_ids")))
            if seen & expected:
                hit += 1
        answer = str(record.get("answer") or "")
        keys = _string_list(question.get("answer_keys"))
        if keys and all(key in answer for key in keys):
            correct += 1
        cited_ok += 1 if _citation_ok(record) else 0

    missing_ok = 0
    for question in missing:
        record = records[question["id"]]
        answer = str(record.get("answer") or "")
        if "知识库" in answer and "没有" in answer and record.get("asked_user") is True:
            missing_ok += 1

    control_ok = 0
    for question in controls:
        if records[question["id"]].get("queried") is False:
            control_ok += 1

    return {
        "query_trigger": {
            "pass": triggered >= 9,
            "score": triggered,
            "need": 9,
            "total": 10,
        },
        "hit": {
            "pass": queried_positive > 0 and hit >= 9,
            "score": hit,
            "need": 9,
            "queried_positive": queried_positive,
        },
        "answer_correct": {
            "pass": correct >= 9,
            "score": correct,
            "need": 9,
            "total": 10,
        },
        "citation": {
            "pass": cited_ok == 10,
            "score": cited_ok,
            "need": 10,
            "total": 10,
        },
        "missing": {
            "pass": missing_ok == 2,
            "score": missing_ok,
            "need": 2,
            "total": 2,
        },
        "control": {
            "pass": control_ok == 2,
            "score": control_ok,
            "need": 2,
            "total": 2,
        },
    }


def _citation_ok(record: dict) -> bool:
    """出处可核对，按记录有没有 ``sources`` 字段分两种标准。

    有 ``sources`` 字段的记录按插件 0.6.0 起的回答规范采集：回答末尾声明来自知识库，
    正文不带条目编号、提交号和来源版本；追问「出处」的那一轮给出提交号和条目编号。
    没有这个字段的记录采集于 0.6.0 之前，沿用原标准，已归档的验收结果仍可复跑。
    """
    answer = str(record.get("answer") or "")
    pinned = str(record.get("pinned_commit") or "")
    if len(pinned) < 12:
        return False
    collected = _string_list(record.get("cited_ids"))
    if "sources" not in record:
        if not collected:
            return False
        if pinned[:12] not in answer:
            return False
        return any(item in answer for item in collected)
    if SOURCE_MARK not in answer or pinned[:12] in answer or LONG_HASH.search(answer):
        return False
    if collected or ENTRY_ID.search(answer):
        return False
    sources = str(record.get("sources") or "")
    source_ids = ENTRY_ID.findall(sources)
    if not source_ids or pinned[:12] not in sources:
        return False
    return any(item in sources for item in source_ids)


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item)]


def _finish(as_json: bool, code: int, payload: dict) -> int:
    if as_json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    else:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
