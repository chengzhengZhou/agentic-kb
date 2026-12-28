---
description: 生成知识仓库骨架。参数原样传入。
argument-hint: "--path <dir> --domain-name <name> --domain-code <code> [--system <name>]"
---

# init

读取并执行 `workflows/init.md`。

参数原样来自 `$ARGUMENTS`。`--path`、`--domain-name`、`--domain-code` 必填。`--system` 可重复。逻辑动作：执行命令、读文件、问用户。不提交，不推送。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

编排：

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则给出 reason 与 fix 并停止。
2. 执行 `python3 <plugin-root>/scripts/init_kb.py --path <dir> --domain-name <name> --domain-code <code>`，有系统名时重复 `--system`。
3. 执行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`。失败项须为 0。空库允许尚无条目文件。
4. 提示主维护者自行检查后提交并添加 remote。不提交、不推送。
