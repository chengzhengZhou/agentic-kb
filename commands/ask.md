---
description: 显式查询已连接的知识库。
argument-hint: "<问题>"
---

# ask

读取并执行 `workflows/ask.md`。`workflows/query.md` 是同一套查询步骤。

参数原样来自 `$ARGUMENTS`，作为问题文本。查询步骤与技能 kb-query 第 1 至 6 步相同，必须使用会话启动上下文里的 `kb_session_id`。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

编排：

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则停止。
2. 读取会话键。没有会话键则停止。
3. 执行 `python3 <plugin-root>/scripts/sync_mirror.py --resolve --cwd <项目根> --session <session_id> --json`。
4. 用 `python3 <plugin-root>/scripts/sync_mirror.py --cat <path> --session <session_id>` 读取已固定提交上的 `AGENTS.md`、`knowledge/overview.md`、`knowledge/index.md`，再按索引加载时机打开命中文件。
5. 需要按编号、标题、别名定位时，执行 `python3 <plugin-root>/scripts/search.py --kb-root <mirror_path> --commit <pinned_commit> --query <text>`。
6. 只根据读到的条目回答。回答里不写提交号、条目编号和来源版本，有来自知识库的业务结论时末尾单独一行写 `（业务结论来自知识库，需要出处时告诉我）`。参数以 `带出处` 开头时，去掉这三个字，其余作为问题，末尾不写这一行，按技能 kb-query 回答规范的「出处」列出。
