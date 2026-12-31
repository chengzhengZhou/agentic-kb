# kb

知识库插件。共享核心与各宿主适配放在同一仓库，已适配 Claude Code、CodeBuddy 和 Cursor。

P2 起支持：手动录入；本地纯文本文件与飞书 docx、wiki、sheets 入库，带版本追踪与增量比对；代码仓库按系统扫描入库，锁定提交号，并与文档来源交叉核对；问答反馈草稿与提案提交；`review` 审核提案，采纳的落地合入。妙记通道暂不接入。

查询回答写给提问的人看：默认不带条目编号、提交号和来源版本，末尾只写一行来源标记。需要出处时在对话里追问，或者用 `/kb:ask 带出处 <问题>`（Cursor 是 `/kb-ask 带出处 <问题>`）。

## 安装

三个宿主从同一个仓库安装。Claude Code 与 CodeBuddy 的入口是 `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect`、`/kb:review`。Cursor 的入口是 `/kb-init`、`/kb-ingest`、`/kb-ask`、`/kb-connect`、`/kb-review`。

Claude Code，见 [hosts/claude-code/INSTALL.md](hosts/claude-code/INSTALL.md)：

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

CodeBuddy，见 [hosts/codebuddy/INSTALL.md](hosts/codebuddy/INSTALL.md)：

```text
codebuddy plugin marketplace add chengzhengZhou/agentic-kb
codebuddy plugin install kb@agentic-kb
```

Cursor，见 [hosts/cursor/INSTALL.md](hosts/cursor/INSTALL.md)。在 Cursor 的 Plugins 里导入本仓库后安装 `kb`。

安装后新开会话。Claude Code 与 CodeBuddy 的插件列表里应能看到 `kb@agentic-kb`；Cursor 里应能看到 `kb`。

版本以 `version-policy.json` 的 `plugin_version` 为准，各宿主清单与它一致。发布前运行 `python3 scripts/check_version.py` 和 `python3 scripts/check_shared_core.py`。

飞书通道需要 lark-cli 已安装并登录；代码通道需要能访问代码仓库；提案提交与审核需要能访问知识仓库。
