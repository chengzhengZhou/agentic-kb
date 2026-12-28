# query

显式查询与技能 kb-query 使用同一套步骤。问题文本来自入口参数。

1. 执行命令：`python3 "$KB_PLUGIN_ROOT/scripts/preflight.py"`。失败则停止并给出修复办法。
2. 从会话启动注入的 `kb_session_id` 行读取会话键。没有该行则停止，回答拿不到会话键。不得改用工作目录、进程号或仓库键。然后执行：
   `python3 "$KB_PLUGIN_ROOT/scripts/sync_mirror.py" --resolve --cwd <项目根> --session <session_id> --json`
   得到 `pinned_commit` 与 `mirror_path`。
3. 用下面的命令读取该提交上的文件：
   `python3 "$KB_PLUGIN_ROOT/scripts/sync_mirror.py" --cat AGENTS.md --session <session_id>`
   `python3 "$KB_PLUGIN_ROOT/scripts/sync_mirror.py" --cat knowledge/overview.md --session <session_id>`
   `python3 "$KB_PLUGIN_ROOT/scripts/sync_mirror.py" --cat knowledge/index.md --session <session_id>`
4. 按索引「加载时机」打开命中文件，仍用 `--cat`。需要按编号、标题、别名定位时调用：
   `python3 "$KB_PLUGIN_ROOT/scripts/search.py" --kb-root <mirror_path> --commit <pinned_commit> --query <text>`
5. 只根据读到的条目回答。不打开镜像工作区里未固定的文件，不凭路径猜测未索引文件。
6. 按技能 kb-query 的回答规范回答。

未连接：查询停止，回答说明未连接。
项目登记的库不可访问：说明原因并询问，不改用默认库。
从未成功克隆：回答说明无法读取知识库。
离线或拉取失败但仍有可固定提交：回答写 `最近同步时间：<last_sync_at 或 从未成功同步>`，并说明可能不是最新。
