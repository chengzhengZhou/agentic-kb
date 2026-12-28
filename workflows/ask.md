# 显式查询流程

1. 解析插件根并运行 preflight。失败则停止并给出修复办法。
2. 读取会话键。没有会话键则停止，并说明拿不到会话键。不得改用工作目录、进程号或仓库键。
3. 运行：

```text
python3 <plugin-root>/scripts/sync_mirror.py --resolve --cwd <项目根> --session <session_id> --json
```

得到 `pinned_commit` 与 `mirror_path`。未连接则停止。项目登记的库不可访问时说明原因，不改用默认库。
4. 只通过下面的命令读已固定提交上的文件，不打开镜像工作区里未固定的文件，也不直接执行 `git show`：

```text
python3 <plugin-root>/scripts/sync_mirror.py --cat <repo相对路径> --session <session_id>
```

先读 `AGENTS.md`、`knowledge/overview.md`、`knowledge/index.md`，再按索引「加载时机」打开命中文件。
5. 需要按编号、标题或别名定位时：

```text
python3 <plugin-root>/scripts/search.py --kb-root <mirror_path> --commit <pinned_commit> --query <text>
```

6. 只根据读到的条目回答。用了知识库时，回答末尾一行写主干提交号前 12 位和条目编号，并给出来源版本。置信度不是 confirmed、状态不是 active、或视角为规划的条目，不能单独作为依据。`offline` 为真时写最近同步时间，并说明可能不是最新。查不到时写明知识库没有该内容，并向使用者提问。
