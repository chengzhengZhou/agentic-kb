# kb

知识库插件。共享核心与 Claude Code 适配放在同一仓库。

P1 起支持：手动录入；本地纯文本文件与飞书 docx、wiki、sheets 入库，带版本追踪与增量比对；问答反馈草稿与提案提交。妙记通道暂不接入。代码通道与审核在后续阶段。

## 安装

见 [hosts/claude-code/INSTALL.md](hosts/claude-code/INSTALL.md)。

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

安装后新开会话。`claude plugin list` 应能看到 `kb@agentic-kb`，并出现 `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect`。

版本以 `version-policy.json` 的 `plugin_version` 为准。发布前运行 `python3 scripts/check_version.py`。

飞书通道需要 lark-cli 已安装并登录；提案提交需要能访问知识仓库。
