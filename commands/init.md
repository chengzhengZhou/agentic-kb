# init

建库。参数：`--path <dir>` 必填；`--domain-name` `--domain-code` 必填；`--system` 可重复。

编排：

1. 解析插件根（环境变量 `KB_PLUGIN_ROOT`，否则向上查找含 `version-policy.json` 的目录）。
2. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则给出 reason 与 fix 并停止。
3. 执行 `python3 <plugin-root>/scripts/init_kb.py --path <dir> --domain-name <name> --domain-code <code>`，有系统名时重复 `--system`。
4. 执行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`。失败项须为 0。空库允许尚无条目文件。
5. 提示主维护者自行检查后提交并添加 remote。不提交、不推送。

流程正文见 `workflows/init.md`。
