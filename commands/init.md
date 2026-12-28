---
description: 生成知识仓库骨架。参数原样传入。
argument-hint: "--path <dir> --domain-name <name> --domain-code <code> [--system <name>]"
---

读取并执行 `workflows/init.md`。

参数原样来自 `$ARGUMENTS`。`--path`、`--domain-name`、`--domain-code` 必填。`--system` 可重复。

逻辑动作：执行命令、读文件、问用户。不提交，不推送。
