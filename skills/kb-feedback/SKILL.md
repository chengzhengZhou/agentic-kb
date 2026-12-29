---
name: kb-feedback
description: 当使用者回答了关于业务知识的提问、纠正了基于知识库的说法，或在对话中做出业务或架构决策时使用。把问答整理成知识库反馈草稿，在任务收尾时确认是否提交。使用者不必输入命令。
---

# kb-feedback

读取并执行 `workflows/feedback.md`。

脚本路径在运行时解析：已设置 `KB_PLUGIN_ROOT` 时用该目录，否则使用含 `version-policy.json` 的插件根。下文 `<plugin-root>` 即解析后的目录。只调用该目录下的真实脚本 `draft.py`、`proposal.py`、`scan_secrets.py`。

1. 出现下面任一情况时记一条候选：使用者回答了 Agent 关于业务知识的提问；使用者纠正了 Agent 基于知识库的说法；对话中做出了业务或架构决策。使用者回答不了时记一条“登记知识缺口”。
2. 执行 `python3 <plugin-root>/scripts/draft.py status --json`。`reminders` 为 `false` 时不记。
3. 按 `workflows/feedback.md` 的字段表整理 JSON，执行 `python3 <plugin-root>/scripts/draft.py add --in <json 文件> --session <会话键> --json`。会话键取自会话启动上下文的 `kb_session_id` 行。
4. 任务收尾时，执行 `python3 <plugin-root>/scripts/draft.py list --session <会话键> --json`，把草稿逐条列给使用者，问一次是否提交。
5. 提交时依次执行 `proposal.py new`、`proposal.py check`、`proposal.py scan`，把提案全文和检查结果给使用者看，经同意后执行 `proposal.py submit --yes`。
6. 任何情况下都不在未经使用者确认时提交。使用者原话逐字保留，不改写。
