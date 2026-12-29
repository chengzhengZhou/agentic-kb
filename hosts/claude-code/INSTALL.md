# 安装

在已安装 Claude Code 的环境执行：

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

安装后新开会话。

验收：

- `claude plugin list` 可见 `kb@agentic-kb`
- `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect`、`/kb:review` 可见
- 新会话在已连接项目里能看到会话启动提示
- 本机有未提交的反馈草稿时，提示末尾多一行“本机有未提交的知识库反馈草稿”

飞书通道另需 lark-cli 已安装并登录。代码通道需要本机能访问代码仓库，Git 2.10 以上。

升级走宿主的插件更新。本插件不提供 update 入口。知识仓库和 `.kb.yaml` 不保存插件安装路径。

`.claude-plugin/marketplace.json` 保留 `owner` 字段，且 `owner.name` 为 `agentic-kb`。Claude Code 校验市场清单时要求 `name`、`owner`、`plugins`，`owner.name` 不能为空。该字段只满足宿主校验，不是知识库维护者名单。
