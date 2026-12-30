---
name: kb-review
description: 审核知识库的待审提案：列出、自动检查，按主维护者的决定落地或退回。仅主维护者使用。
disable-model-invocation: true
argument-hint: "[list | check <提案编号> | decide <提案编号>]"
---

# kb-review

读取并执行 `commands/review.md`。

把本次调用附带的参数文本作为入口参数，对应命令正文里的 `$ARGUMENTS`。不要丢弃换行后的文本。未提供参数时用空串。
