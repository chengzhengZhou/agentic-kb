# 安装

Cursor 读取 `.cursor-plugin/plugin.json` 与 `.cursor-plugin/marketplace.json`。Claude Code 仍读 `.claude-plugin/`，CodeBuddy 仍读 `.codebuddy-plugin/`。

团队市场：在 Cursor 的 Plugins 里导入本仓库，再安装 `kb`。安装后重载窗口，新开 Agent 会话。

本地验收可以把完整插件目录放到 `~/.cursor/plugins/local/kb`，其中须含 `.cursor-plugin/plugin.json`。不要只复制 `hosts/cursor/`。

验收：

- Customize 或插件列表里可见 `kb`
- `/kb-init`、`/kb-ingest`、`/kb-ask`、`/kb-connect`、`/kb-review` 可见
- 新会话在已连接项目里能看到会话启动提示
- 本机有未提交的反馈草稿时，提示末尾多一行“本机有未提交的知识库反馈草稿”

飞书通道另需 lark-cli 已安装并登录。代码通道需要本机能访问代码仓库，Git 2.10 以上。

升级走宿主的插件更新。本插件不提供 update 入口。知识仓库和 `.kb.yaml` 不保存插件安装路径。

公开入口写作 `/kb-init` 这种形式，对应共享核心的 `init`。技能 `kb-query`、`kb-feedback`、`kb-scan` 仍按原名发现。`.cursor-plugin/plugin.json` 的 `commands` 指向空目录，避免 Cursor 把共享核心的 `commands/` 注册成 `/init` 这类名字。
