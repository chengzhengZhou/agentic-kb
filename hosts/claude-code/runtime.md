# Claude Code 运行时

共享核心只写逻辑动作。本宿主映射如下：

| 逻辑动作 | Claude Code |
|---|---|
| 读文件 | Read |
| 写文件 | Write 或 Edit |
| 执行命令 | Bash |
| 问用户 | 结构化提问 |
| 派发子代理 | Agent，`subagent_type` 取 `agents/` 下的同名文件 |

插件根在运行时解析，不写进知识仓库或 `.kb.yaml`。

1. 会话启动 Hook 若拿到 `CLAUDE_ENV_FILE`，向其中追加 `export KB_PLUGIN_ROOT=<插件根>`。
2. 之后的 Bash 用解析后的插件根调用 `scripts/preflight.py`、`scripts/init_kb.py`、`scripts/sync_mirror.py`、`scripts/next_id.py`、`scripts/search.py`、`scripts/lint.py`、`scripts/source_read.py`、`scripts/scan_secrets.py`、`scripts/draft.py`、`scripts/proposal.py`、`scripts/review.py`。
3. 若该变量为空，用含 `version-policy.json` 的插件根。会话启动 Hook 调用同一插件根下的 `scripts/preflight.py`。

入口参数原样放在 `$ARGUMENTS`。宿主命令名见 `command-projection.json`。
