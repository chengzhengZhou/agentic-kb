# 问答反馈流程

谁用：使用者在业务项目里和 Agent 对话时，由 Agent 执行。问答反馈只走提案，由主维护者审核。P1 做到推送提案分支为止，不合入。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

本机根目录为 `$KB_HOME`，未设则为 `~/.kb/`。草稿放 `$KB_HOME/drafts/`，不进任何仓库。

## 什么时候记

对话中出现下面任一情况，就记一条候选。候选随对话随时记，提交在任务收尾时集中确认。

- Agent 因为知识库缺内容、置信度低或仍是规划而提问，使用者给了答案。
- 使用者纠正了 Agent 基于知识库给出的说法。
- 对话中做出了业务或架构决策。

使用者回答不了时，记一条类型为“登记知识缺口”的候选，不写条目草稿。

## 记一条候选

1. 执行 `python3 <plugin-root>/scripts/draft.py status --json`。`reminders` 为 `false` 时不记候选，流程到此为止。
2. 按下表整理成 JSON 文件，写在项目目录之外的本机临时位置。

| 字段 | 必填 | 取值 |
|---|---|---|
| `kind` | 是 | `补充知识` `更正已有条目` `确认待定条目` `决策` `登记知识缺口` |
| `question` | 是 | Agent 当时问的 |
| `user_words` | 登记知识缺口以外必填 | 使用者原话，逐字保留，不改写，不概括 |
| `context` | 否 | 项目、需求或任务 |
| `related_ids` | 更正、确认类必填 | 相关条目编号列表 |
| `evidence` | 否 | 代码位置或文档链接。使用者给了出处就写 |
| `entries` | 登记知识缺口以外必填 | 条目草稿列表，每项含 `type` `domain` `title` `status` `confidence` `perspective` `conclusion`，术语可加 `aliases` |
| `open_questions` | 否 | 需要主维护者回答的问题 |

置信度的建议值：普通使用者的一次确认写 `inferred`，并说明不能单独作为依据；使用者表明自己是该领域的负责人时可以写 `confirmed`，由主维护者在审核时确认。

3. 执行：

```text
python3 <plugin-root>/scripts/draft.py add --in <json 文件> --session <会话键> --json
```

会话键取自会话启动上下文的 `kb_session_id` 行。没有该行时省略 `--session`。

4. 告诉使用者已记下一条候选，任务收尾时再确认。不在此时询问是否提交。

## 任务收尾

给出任务总结时：

1. 执行 `python3 <plugin-root>/scripts/draft.py status --json`。`reminders` 为 `false` 时不提醒。
2. 执行 `python3 <plugin-root>/scripts/draft.py list --session <会话键> --json`。没有草稿则不提。
3. 逐条列出类型、问题、使用者原话和拟入库条目的标题，问一次：提交、不提交、修改。
4. 提交的按下节执行。不提交的执行 `python3 <plugin-root>/scripts/draft.py remove <草稿编号>`。修改的改好 JSON 后重新确认。

草稿在本机保留 30 天，到期自动删除，不提交。

## 提交

每条确认提交的草稿：

1. 生成提案：

```text
python3 <plugin-root>/scripts/proposal.py new --draft <草稿编号> --json
```

得到 `work`（本机临时工作副本）与 `proposal_id`。

2. 把 `<work>/proposals/<proposal_id>.md` 的全文给使用者看。执行检查与扫描：

```text
python3 <plugin-root>/scripts/proposal.py check --work <work> --json
python3 <plugin-root>/scripts/proposal.py scan --work <work> --json
```

3. 处理结果：
   - `check` 的 `ok` 为 `false`：按 `findings` 修改草稿 JSON，重新执行 `draft.py remove` 与 `draft.py add`，再执行 `proposal.py clean --work <work>` 后回到第 1 步。
   - `scan` 有命中：把命中的行给使用者看，由使用者决定删改。命中凭据或带凭据的链接时不能提交。
   - 两项都通过：向使用者确认是否推送。
4. 使用者同意后执行：

```text
python3 <plugin-root>/scripts/proposal.py submit --work <work> --yes --json
```

5. 按结果回报：
   - `pushed` 为 `true`：告知提案编号，说明已进入待审核列表，主维护者审核后生效。
   - `reason` 为 `push_failed`：说明本机没有推送权限。提案保留在工作副本里，提示补齐权限后重试，或把提案文件转交主维护者。
   - `reason` 为 `git_identity_missing`：按 `fix` 设置本机 git 提交人后重试。

任何情况下都不在未经使用者确认时执行 `submit`。

## 撤回

已经推送、审核尚未处理时，经使用者同意后执行：

```text
python3 <plugin-root>/scripts/proposal.py withdraw --repository <知识仓库地址> --id <提案编号> --yes --json
```

这只删除远端提案分支。合并请求需要在托管平台上关闭。推送过的内容在分支删除前对远端可见，所以提交前的敏感信息检查比事后撤回可靠。
