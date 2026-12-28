# 安装

在已安装 Claude Code 的环境执行：

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

安装后新开会话。

验收：

- `claude plugin list` 可见 `kb@agentic-kb`
- `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect` 可见
- 新会话在已连接项目里能看到会话启动提示

升级走宿主的插件更新。本插件不提供 update 入口。知识仓库和 `.kb.yaml` 不保存插件安装路径。
