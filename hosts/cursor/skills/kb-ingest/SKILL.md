---
name: kb-ingest
description: 在知识仓库工作副本中入库：手动录入，或读取本地纯文本文件、飞书来源与代码仓库。
disable-model-invocation: true
argument-hint: "[--path <dir>]"
---

# kb-ingest

读取并执行 `commands/ingest.md`。

把本次调用附带的参数文本作为入口参数，对应命令正文里的 `$ARGUMENTS`。不要丢弃换行后的文本。未提供参数时用空串。
