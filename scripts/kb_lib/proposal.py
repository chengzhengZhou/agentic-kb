"""Proposal work copies, checks and submission (P1 design, section 4.7)."""

from __future__ import annotations

import re
import shutil
import secrets
from datetime import date
from pathlib import Path
from typing import Any

from .cli import load_version_policy
from .drafts import load_draft, remove_draft, save_draft
from .gitops import GitError, resolve_trunk, run_git
from .kb_meta import MetaError, redact_secrets
from .lint_proposal import PROPOSAL_ID_RE, run_proposal_lint
from .secrets import scan_text
from .state import kb_home, mirror_repo, repo_key, resolve_repository

PROPOSAL_BRANCH_PREFIX = "proposal/"
BLOCKING_KINDS = {"cred", "cred-url"}


class ProposalError(RuntimeError):
    def __init__(self, reason: str, detail: str = "", fix: str = "") -> None:
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail
        self.fix = fix


def new_proposal_id(today: date | None = None) -> str:
    stamp = (today or date.today()).strftime("%Y%m%d")
    return f"PROP-{stamp}-{secrets.token_hex(3)}"


def work_dir() -> Path:
    return kb_home() / "work"


def submitter_name() -> str:
    proc = run_git(["config", "--get", "user.name"], check=False)
    return proc.stdout.strip() or "未署名"


def render_proposal(draft: dict[str, Any], proposal_id: str, today: date | None = None) -> str:
    day = (today or date.today()).isoformat()
    version = str(load_version_policy().get("plugin_version", ""))
    related = draft.get("related_ids") or []
    evidence = draft.get("evidence") or []
    questions = draft.get("open_questions") or []
    lines = [f"# 提案 {proposal_id}", ""]
    fields = [
        ("来源", "问答反馈"),
        ("类型", str(draft.get("kind", ""))),
        ("问题", str(draft.get("question") or "无")),
        ("使用者原话", str(draft.get("user_words") or "无")),
        ("上下文", str(draft.get("context") or "无")),
        ("相关条目", ", ".join(str(item) for item in related) if related else "无"),
        ("证据", "\n".join(str(item) for item in evidence) if evidence else "无"),
        ("提交人", submitter_name()),
        ("提交日期", day),
        ("审核决定", "待审"),
        ("审核人", "无"),
        ("审核日期", "无"),
        ("对应条目编号", "无"),
        ("修改说明", "无"),
        ("插件版本", version),
    ]
    for name, value in fields:
        lines.append(f"- {name}：{_one_line(value)}")
    lines.append("")
    lines.append("## 待确认问题")
    lines.append("")
    if questions:
        lines.extend(f"- {item}" for item in questions)
    else:
        lines.append("无")
    lines.append("")
    lines.append("## 条目草稿")
    lines.append("")
    for entry in draft.get("entries") or []:
        lines.extend(_render_entry(entry, proposal_id, day))
    return "\n".join(lines).rstrip("\n") + "\n"


def _one_line(value: str) -> str:
    return value.strip().replace("\n", "\n  ")


def _render_entry(entry: dict[str, Any], proposal_id: str, day: str) -> list[str]:
    entry_id = f"{entry['type']}-{entry['domain']}-000"
    lines = [f"### {entry_id} {entry['title']}", ""]
    fields = [
        ("状态", str(entry["status"])),
        ("置信度", str(entry["confidence"])),
        ("视角", str(entry["perspective"])),
    ]
    if entry.get("aliases"):
        fields.append(("别名", "，".join(entry["aliases"])))
    fields += [
        ("来源", proposal_id),
        ("来源版本", f"确认 {day}（{day} 读取）"),
        ("首次记录", day),
        ("最近验证", day),
        ("替代", str(entry.get("replaced_by") or "无")),
    ]
    for name, value in fields:
        lines.append(f"- {name}：{value}")
    lines.append("")
    lines.append(f"结论：{entry['conclusion']}")
    lines.append("")
    return lines


def _ensure_git_identity() -> None:
    email = run_git(["config", "--get", "user.email"], check=False).stdout.strip()
    name = run_git(["config", "--get", "user.name"], check=False).stdout.strip()
    if not email or not name:
        raise ProposalError(
            "git_identity_missing",
            "本机没有设置 git 提交人",
            "执行 git config --global user.name \"<姓名>\" 与 git config --global user.email \"<邮箱>\"",
        )


def new_proposal(draft_id: str) -> dict[str, Any]:
    draft = load_draft(draft_id)
    if draft is None:
        raise ProposalError("draft_missing", f"草稿不存在：{draft_id}")
    repository = str(draft.get("repository") or "").strip()
    if not repository:
        try:
            repository, _source = resolve_repository(None)
        except MetaError as exc:
            raise ProposalError("no_repository", str(exc), "先在项目里查询一次知识库，或执行 connect") from exc
        draft["repository"] = repository
        save_draft(draft)
    mirror = mirror_repo(repo_key(repository))
    if not mirror.is_dir():
        raise ProposalError("mirror_missing", "本机没有该知识仓库的镜像", "先在项目里查询一次知识库，再提交反馈")
    _ensure_git_identity()

    proposal_id = new_proposal_id()
    work = work_dir() / proposal_id
    if work.exists():
        raise ProposalError("work_exists", f"工作副本已存在：{work}")
    work.parent.mkdir(parents=True, exist_ok=True)
    proc = run_git(["clone", "--quiet", "--", str(mirror), str(work)], check=False)
    if proc.returncode != 0:
        raise ProposalError("clone_failed", redact_secrets((proc.stderr or "克隆镜像失败").strip()[:200]))
    try:
        run_git(["remote", "set-url", "origin", repository], cwd=work)
        branch = PROPOSAL_BRANCH_PREFIX + proposal_id
        run_git(["checkout", "--quiet", "-b", branch], cwd=work)
        rel = f"proposals/{proposal_id}.md"
        target = work / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_proposal(draft, proposal_id), encoding="utf-8")
        run_git(["add", rel], cwd=work)
        run_git(["commit", "--quiet", "-m", f"提案 {proposal_id}：{draft.get('kind', '')}"], cwd=work)
    except GitError as exc:
        shutil.rmtree(work, ignore_errors=True)
        raise ProposalError("work_failed", redact_secrets(str(exc))) from exc
    draft["proposal_id"] = proposal_id
    save_draft(draft)
    return {"ok": True, "proposal_id": proposal_id, "work": str(work), "branch": branch, "file": rel}


def proposal_files(work: Path) -> list[Path]:
    folder = work / "proposals"
    return sorted(p for p in folder.glob("PROP-*.md") if p.is_file()) if folder.is_dir() else []


def check_work(work: Path) -> dict[str, Any]:
    if not (work / "KB.yaml").is_file():
        raise ProposalError("not_work_copy", f"不是知识仓库工作副本：{work}")
    files = proposal_files(work)
    if len(files) != 1:
        raise ProposalError("file_count", f"提案分支须恰好一个提案文件，当前 {len(files)} 个")
    _trunk, trunk_commit = resolve_trunk(work)
    changed = run_git(["diff", "--name-only", f"{trunk_commit}..HEAD"], cwd=work).stdout.split("\n")
    changed = [line.strip() for line in changed if line.strip()]
    expected = files[0].relative_to(work).as_posix()
    findings, fail_count = run_proposal_lint(work)
    return {
        "ok": fail_count == 0 and changed == [expected],
        "fail_count": fail_count,
        "findings": [item.render() for item in findings],
        "changed_files": changed,
        "single_file": changed == [expected],
    }


def scan_work(work: Path) -> dict[str, Any]:
    hits: list[dict[str, Any]] = []
    for path in proposal_files(work):
        for line, kind, excerpt in scan_text(path.read_text(encoding="utf-8")):
            hits.append({"line": line, "kind": kind, "excerpt": excerpt, "file": path.name})
    blocking = [item for item in hits if item["kind"] in BLOCKING_KINDS]
    return {"ok": not blocking, "hits": hits, "blocking": len(blocking)}


def submit_proposal(work: Path, confirmed: bool) -> dict[str, Any]:
    if not confirmed:
        raise ProposalError("not_confirmed", "没有 --yes", "先向使用者展示提案全文，确认后加 --yes 重试")
    check = check_work(work)
    if not check["ok"]:
        raise ProposalError("check_failed", "；".join(check["findings"][:5]) or "提案分支改动的文件不止一个", "按草稿检查结果修改后重新提交")
    scan = scan_work(work)
    if not scan["ok"]:
        raise ProposalError(
            "secret_found",
            "；".join(f"第 {item['line']} 行 {item['kind']}" for item in scan["hits"]),
            "把命中的内容给使用者看，由使用者删改后再提交",
        )
    proposal_id = proposal_files(work)[0].stem
    branch = PROPOSAL_BRANCH_PREFIX + proposal_id
    trunk, _commit = resolve_trunk(work)
    title = f"提案 {proposal_id}"
    proc = run_git(
        [
            "push", "--set-upstream",
            "-o", "merge_request.create",
            "-o", f"merge_request.target={trunk}",
            "-o", f"merge_request.title={title}",
            "-o", "merge_request.remove_source_branch",
            "origin", branch,
        ],
        cwd=work,
        check=False,
    )
    if proc.returncode != 0:
        raise ProposalError(
            "push_failed",
            redact_secrets((proc.stderr or proc.stdout or "推送失败").strip()[-300:]),
            "提案已保存在本机工作副本。补齐知识仓库的推送权限后重试，或把 proposals/ 下的提案文件转交主维护者",
        )
    _discard(work)
    draft = _draft_for(proposal_id)
    if draft:
        remove_draft(draft)
    return {"ok": True, "proposal_id": proposal_id, "branch": branch, "pushed": True, "merge_request": "requested"}


def _draft_for(proposal_id: str) -> str | None:
    folder = kb_home() / "drafts"
    for path in folder.glob("d-*.json") if folder.is_dir() else []:
        data = load_draft(path.stem)
        if data and data.get("proposal_id") == proposal_id:
            return path.stem
    return None


def list_remote(repository: str) -> list[dict[str, Any]]:
    proc = run_git(["ls-remote", "--heads", repository, f"refs/heads/{PROPOSAL_BRANCH_PREFIX}*"], check=False)
    if proc.returncode != 0:
        raise ProposalError("remote_failed", redact_secrets((proc.stderr or "读取远端失败").strip()[:200]))
    items: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        name = ref.strip().rsplit("/", 1)[-1]
        if PROPOSAL_ID_RE.fullmatch(name):
            items.append({"proposal_id": name, "commit": sha.strip()})
    return items


def withdraw(repository: str, proposal_id: str, confirmed: bool) -> dict[str, Any]:
    if not PROPOSAL_ID_RE.fullmatch(proposal_id):
        raise ProposalError("bad_id", f"提案编号格式非法：{proposal_id}")
    if not confirmed:
        raise ProposalError("not_confirmed", "没有 --yes", "撤回会删除远端分支，确认后加 --yes")
    proc = run_git(["push", repository, "--delete", f"{PROPOSAL_BRANCH_PREFIX}{proposal_id}"], check=False)
    if proc.returncode != 0:
        raise ProposalError("push_failed", redact_secrets((proc.stderr or "删除远端分支失败").strip()[:200]))
    return {"ok": True, "proposal_id": proposal_id, "branch_deleted": True, "merge_request": "请在托管平台关闭合并请求"}


def discard_work(work: Path) -> bool:
    root = work_dir().resolve()
    target = work.resolve()
    if target.parent != root or not target.is_dir():
        raise ProposalError("not_work_copy", f"不是提案工作副本：{work}")
    _discard(work)
    return True


def _discard(work: Path) -> None:
    shutil.rmtree(work, ignore_errors=True)


__all__ = [
    "ProposalError",
    "check_work",
    "discard_work",
    "list_remote",
    "new_proposal",
    "proposal_files",
    "render_proposal",
    "scan_work",
    "submit_proposal",
    "withdraw",
]
