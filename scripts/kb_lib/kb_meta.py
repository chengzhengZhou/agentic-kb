"""Read and validate KB.yaml and project .kb.yaml."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .yaml_lite import YamlError, load_yaml_file

DOMAIN_CODE = re.compile(r"^[A-Z][A-Z0-9]{1,15}$")
DEFAULT_HIGH_RISK = [
    "系统职责或边界",
    "数据归属",
    "核心流程",
    "状态流转",
    "涉及资金的规则",
]
ROLES = {"owner", "agent"}


class MetaError(ValueError):
    """KB metadata is missing or invalid."""


def load_kb_yaml(kb_root: Path) -> dict[str, Any]:
    path = kb_root / "KB.yaml"
    if not path.is_file():
        raise MetaError("缺少 KB.yaml")
    try:
        data = load_yaml_file(path)
    except YamlError as exc:
        raise MetaError(f"KB.yaml 无法解析：{exc}") from exc
    if not isinstance(data, dict):
        raise MetaError("KB.yaml 须为映射")
    return normalize_kb_yaml(data)


def normalize_kb_yaml(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    scope = out.get("scope")
    if not isinstance(scope, dict):
        raise MetaError("缺少 scope")
    domains = scope.get("domains")
    if not isinstance(domains, list) or not domains:
        raise MetaError("scope.domains 须为非空列表")
    codes: list[str] = []
    for item in domains:
        if not isinstance(item, dict):
            raise MetaError("scope.domains 每项须为映射")
        name = item.get("name")
        code = item.get("code")
        if not isinstance(name, str) or not name.strip():
            raise MetaError("领域 name 不能为空")
        if not isinstance(code, str) or not DOMAIN_CODE.fullmatch(code):
            raise MetaError(f"领域 code 非法：{code}")
        codes.append(code)
    systems = scope.get("systems", [])
    if systems is None:
        systems = []
    if not isinstance(systems, list) or any(not isinstance(x, str) for x in systems):
        raise MetaError("scope.systems 须为字符串列表")
    scope = dict(scope)
    scope["systems"] = systems
    out["scope"] = scope
    out["_domain_codes"] = codes

    maintainers = out.get("maintainers")
    if not isinstance(maintainers, list) or not maintainers:
        raise MetaError("maintainers 须为非空列表")
    owners = 0
    for item in maintainers:
        if not isinstance(item, dict):
            raise MetaError("maintainers 每项须为映射")
        if not isinstance(item.get("name"), str) or not str(item.get("name")).strip():
            raise MetaError("维护者 name 不能为空")
        role = item.get("role")
        if role not in ROLES:
            raise MetaError(f"维护者 role 非法：{role}")
        if role == "owner":
            owners += 1
    if owners < 1:
        raise MetaError("至少一名 owner")

    domain_owners = out.get("domain_owners", [])
    if domain_owners is None:
        domain_owners = []
    if not isinstance(domain_owners, list):
        raise MetaError("domain_owners 须为列表")
    for item in domain_owners:
        if not isinstance(item, dict):
            raise MetaError("domain_owners 每项须为映射")
        domain = item.get("domain")
        if domain not in codes:
            raise MetaError(f"domain_owners.domain 未登记：{domain}")
        names = item.get("names")
        if not isinstance(names, list) or any(not isinstance(x, str) for x in names):
            raise MetaError("domain_owners.names 须为字符串列表")
    out["domain_owners"] = domain_owners

    topics = out.get("high_risk_topics", DEFAULT_HIGH_RISK)
    if topics is None:
        topics = list(DEFAULT_HIGH_RISK)
    if not isinstance(topics, list) or any(not isinstance(x, str) for x in topics):
        raise MetaError("high_risk_topics 须为字符串列表")
    out["high_risk_topics"] = topics

    out["stale_days"] = _positive_int(out.get("stale_days", 90), "stale_days", 90)
    out["mirror_sync_minutes"] = _positive_int(
        out.get("mirror_sync_minutes", 15), "mirror_sync_minutes", 15
    )
    out["review_timeout_workdays"] = _positive_int(
        out.get("review_timeout_workdays", 5), "review_timeout_workdays", 5
    )

    version = out.get("format_version")
    if not isinstance(version, int):
        raise MetaError("format_version 须为整数")
    return out


def _positive_int(value: Any, name: str, default: int) -> int:
    if value is None:
        return default
    if not isinstance(value, int) or value < 1:
        raise MetaError(f"{name} 须为 >= 1 的整数")
    return value


def domain_codes(meta: dict[str, Any]) -> list[str]:
    return list(meta.get("_domain_codes") or [])


def load_project_kb(path: Path) -> dict[str, Any]:
    try:
        data = load_yaml_file(path)
    except YamlError as exc:
        raise MetaError(f".kb.yaml 无法解析：{exc}") from exc
    if not isinstance(data, dict):
        raise MetaError(".kb.yaml 须为映射")
    repo = data.get("repository")
    if not isinstance(repo, str) or not repo.strip():
        raise MetaError(".kb.yaml 缺少 repository")
    validate_repository_url(repo.strip(), allow_local_git=True)
    return data


def find_project_registration(cwd: Path) -> tuple[Path, dict[str, Any]] | None:
    current = cwd.resolve()
    for candidate in [current, *current.parents]:
        marker = candidate / ".kb.yaml"
        if marker.is_file():
            return candidate, load_project_kb(marker)
    return None


_ABS_PATH = re.compile(r"^(/|\\\\|[A-Za-z]:[\\/]|file:)", re.IGNORECASE)
_USERINFO = re.compile(r"://[^/\s]+:[^/\s]+@")
_SSH_PASSWORD = re.compile(r"^[^@\s]+:[^@\s]+@")


def validate_repository_url(url: str, allow_local_git: bool = False) -> str:
    value = url.strip()
    if not value:
        raise MetaError("知识仓库地址为空")
    if _ABS_PATH.search(value):
        raise MetaError("知识仓库地址不能是本机绝对路径")
    if _USERINFO.search(value):
        raise MetaError("知识仓库地址不能含用户名密码")
    parsed = urlparse(value)
    if parsed.username or parsed.password:
        raise MetaError("知识仓库地址不能含用户名密码")
    if parsed.scheme in {"http", "https", "git", "ssh"}:
        if not parsed.hostname:
            raise MetaError("知识仓库地址缺少主机名")
        if parsed.scheme == "git" and parsed.hostname in {"127.0.0.1", "localhost"}:
            if not allow_local_git:
                # Still a network URL, not an absolute path; accepted for clone.
                pass
        return value
    if value.startswith("git@") and ":" in value:
        if _SSH_PASSWORD.search(value):
            raise MetaError("知识仓库地址不能含用户名密码")
        return value
    raise MetaError("知识仓库地址格式无法识别")


def redact_secrets(text: str) -> str:
    redacted = _USERINFO.sub("://***:***@", text)
    redacted = re.sub(
        r"(access_token|token|password|secret)=([^&\s]+)",
        r"\1=***",
        redacted,
        flags=re.IGNORECASE,
    )
    return redacted
