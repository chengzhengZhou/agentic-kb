# 显式查询流程

显式查询与技能 kb-query、`workflows/query.md` 使用同一套步骤。问题文本来自入口参数。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则停止并给出修复办法。
2. 从会话启动注入的 `kb_session_id` 行读取会话键。没有该行则停止，并说明拿不到会话键。不得改用工作目录、进程号或仓库键。然后执行：

```text
python3 <plugin-root>/scripts/sync_mirror.py --resolve --cwd <项目根> --session <session_id> --json
```

得到 `pinned_commit` 与 `mirror_path`。未连接则停止，回答说明未连接。项目登记的库不可访问时说明原因并询问，不改用默认库。从未成功克隆时，回答说明无法读取知识库。
3. 只通过下面的命令读已固定提交上的文件，不打开镜像工作区里未固定的文件，也不直接执行 `git show`：

```text
python3 <plugin-root>/scripts/sync_mirror.py --cat AGENTS.md --session <session_id>
python3 <plugin-root>/scripts/sync_mirror.py --cat knowledge/overview.md --session <session_id>
python3 <plugin-root>/scripts/sync_mirror.py --cat knowledge/index.md --session <session_id>
```

再按索引「加载时机」打开命中文件，仍用 `--cat`。
4. 需要按编号、标题或别名定位时：

```text
python3 <plugin-root>/scripts/search.py --kb-root <mirror_path> --commit <pinned_commit> --query <text>
```

5. 只根据读到的条目回答。不凭路径猜测未索引文件。
6. 按技能 kb-query 的回答规范回答。用了知识库时，回答末尾一行写主干提交号前 12 位和条目编号，并给出来源版本。置信度不是 confirmed、状态不是 active、或视角为规划的条目，不能单独作为依据。离线或拉取失败但仍有可固定提交时，写 `最近同步时间：<last_sync_at 或 从未成功同步>`，并说明可能不是最新。查不到时写明知识库没有该内容，并向使用者提问。
