---
name: kb-init
description: 生成知识仓库骨架。参数原样传入。主维护者建库时使用。
disable-model-invocation: true
argument-hint: "--path <dir> --domain-name <name> --domain-code <code> [--system <name>]"
---

# kb-init

读取并执行 `commands/init.md`。

把本次调用附带的参数文本作为入口参数，对应命令正文里的 `$ARGUMENTS`。不要丢弃换行后的文本。未提供参数时用空串。
