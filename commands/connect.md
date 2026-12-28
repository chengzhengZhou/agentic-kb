---
description: 把一个知识仓库记为默认知识库。
argument-hint: "<知识仓库地址>"
---

# connect

读取并执行 `workflows/connect.md`。

参数原样来自 `$ARGUMENTS`，作为知识仓库地址。项目已有 `.kb.yaml` 时不必执行本入口。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。详设第 3.1 节没有 connect 专用脚本。本入口按第 7.4 节写入本机配置，再调用 `sync_mirror.py`。

编排：

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则停止。
2. 校验地址：无凭据、非本机绝对路径、非 `file://`。
3. 写入 `$KB_HOME/config.json`（未设 `KB_HOME` 则为 `~/.kb/config.json`）的 `default_repository`。只有 connect 写该字段。时间用 UTC、`Z` 结尾。
4. 执行 `python3 <plugin-root>/scripts/sync_mirror.py --repository <url> --json`。失败则保留配置并报告原因。
5. 回报默认库地址与当前主干提交号。
