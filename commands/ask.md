# ask

显式查询。参数：问题文本。

编排与自动查询相同，且必须使用会话键：

1. 执行 preflight。
2. 读取会话键。没有会话键则停止。
3. 执行 `python3 <plugin-root>/scripts/sync_mirror.py --resolve --cwd <项目根> --session <session_id> --json`。
4. 用 `sync_mirror.py --cat <path> --session <session_id>` 读取已固定提交上的 `AGENTS.md`、`knowledge/overview.md`、`knowledge/index.md`，再按索引加载时机打开命中文件。
5. 需要按编号、标题、别名定位时，执行 `python3 <plugin-root>/scripts/search.py --kb-root <mirror_path> --commit <pinned_commit> --query <text>`。
6. 只根据读到的条目回答。流程正文见 `workflows/ask.md`。
