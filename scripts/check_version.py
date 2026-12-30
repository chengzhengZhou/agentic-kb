#!/usr/bin/env python3
"""Check plugin version consistency against version-policy.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kb_lib.cli import EXIT_FAIL, EXIT_OK, bootstrap, load_version_policy, plugin_root  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    bootstrap()
    del argv
    policy = load_version_policy()
    expected = str(policy.get("plugin_version", ""))
    plugin_name = str(policy.get("plugin", "kb"))
    root = plugin_root()
    plugin_json = root / ".claude-plugin" / "plugin.json"
    market_json = root / ".claude-plugin" / "marketplace.json"
    errors: list[str] = []
    plugin_version = _read_plugin_version(plugin_json)
    if plugin_version != expected:
        errors.append(
            f"plugin.json version {plugin_version!r} 不等于 plugin_version {expected!r}"
        )
    # Each host manifest that exists must carry the same version.
    for manifest_dir in sorted(root.glob(".*-plugin")):
        if manifest_dir.name == ".claude-plugin":
            continue
        host_json = manifest_dir / "plugin.json"
        if not host_json.is_file():
            continue
        host_version = _read_plugin_version(host_json)
        if host_version != expected:
            errors.append(
                f"{manifest_dir.name}/plugin.json version {host_version!r} 不等于 plugin_version {expected!r}"
            )
    market_version = _read_marketplace_version(market_json, plugin_name)
    if market_version != expected:
        errors.append(
            f"marketplace.json version {market_version!r} 不等于 plugin_version {expected!r}"
        )
    for manifest_dir in sorted(root.glob(".*-plugin")):
        if manifest_dir.name == ".claude-plugin":
            continue
        host_market = manifest_dir / "marketplace.json"
        if not host_market.is_file():
            continue
        host_market_version = _read_marketplace_version(host_market, plugin_name)
        if host_market_version != expected:
            errors.append(
                f"{manifest_dir.name}/marketplace.json version {host_market_version!r} 不等于 plugin_version {expected!r}"
            )
    if errors:
        for item in errors:
            sys.stdout.write(item + "\n")
        return EXIT_FAIL
    sys.stdout.write("ok\n")
    return EXIT_OK


def _read_plugin_version(path: Path) -> str | None:
    data = _load_json(path)
    if not isinstance(data, dict):
        return None
    value = data.get("version")
    return str(value) if value is not None else None


def _read_marketplace_version(path: Path, plugin_name: str) -> str | None:
    data = _load_json(path)
    if not isinstance(data, dict):
        return None
    plugins = data.get("plugins")
    if isinstance(plugins, list):
        for item in plugins:
            if isinstance(item, dict) and item.get("name") == plugin_name:
                value = item.get("version")
                return str(value) if value is not None else None
    value = data.get("version")
    return str(value) if value is not None else None


def _load_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


if __name__ == "__main__":
    raise SystemExit(main())
