# 安装

在已安装 CodeBuddy Code 的环境执行：

```text
codebuddy plugin marketplace add chengzhengZhou/agentic-kb
codebuddy plugin install kb@agentic-kb
```

安装后新开会话。

验收：

- `codebuddy plugin list` 可见 `kb@agentic-kb`
- `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect`、`/kb:review` 可见
- 新会话在已连接项目里能看到会话启动提示
- 本机有未提交的反馈草稿时，提示末尾多一行“本机有未提交的知识库反馈草稿”

飞书通道另需 lark-cli 已安装并登录。代码通道需要本机能访问代码仓库，Git 2.10 以上。

升级走宿主的插件更新。本插件不提供 update 入口。知识仓库和 `.kb.yaml` 不保存插件安装路径。

`.codebuddy-plugin/plugin.json` 的 `hooks` 指向本目录的 `hooks.json`；Claude Code 读 `.claude-plugin/plugin.json`，绑定的是另一套 Hook。两套 Hook 只在绑定方式上不同，提示内容相同。
