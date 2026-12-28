# 建库流程

主维护者建立知识库。

1. 解析插件根：若设置了 `KB_PLUGIN_ROOT` 则用之，否则从当前脚本或工作区向上找到含 `version-policy.json` 的目录。不要把安装路径写进知识仓库。
2. 运行 `python3 <plugin-root>/scripts/preflight.py`。失败时把 stdout 中的 reason 与 fix 告诉使用者并停止。
3. 运行：

```text
python3 <plugin-root>/scripts/init_kb.py --path <dir> --domain-name <name> --domain-code <code> [--system <name>]...
```

目标已有 `KB.yaml` 时退出 1。脚本复制 `templates/kb/`，写入领域，目录还不是 Git 仓库时执行 `git init -b main`。不添加 remote，不提交，不推送。
4. 运行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`。失败项须为 0。空库允许尚无条目文件。
5. 提示主维护者检查生成结果后自行提交并添加 remote。
