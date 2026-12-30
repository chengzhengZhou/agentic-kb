---
name: kb-ask
description: 显式查询已连接的知识库。
disable-model-invocation: true
argument-hint: "<问题>"
---

# kb-ask

读取并执行 `commands/ask.md`。

把本次调用附带的参数文本作为入口参数，对应命令正文里的 `$ARGUMENTS`。不要丢弃换行后的文本。未提供参数时用空串。
