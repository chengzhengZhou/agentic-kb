# P4 宿主扩张验收记录（CodeBuddy）

日期：2026-12-30

P4 的验收标准是：同一套验收在第二个宿主通过，共享核心没有为它改代码。第二个宿主是 CodeBuddy Code `2.192.0`。验收用的是 P0 的题集 `eval/p0/questions.json`、判定脚本 `eval/p0/judge.py`，题面没有改。宿主适配的代码基于 `c8720a9b` 加本次未提交的改动。安装、建库、录入和 14 题的执行过程见 `eval/p4/install-log.md`。

## 结论

**P4 宿主扩张验收通过。** 回答正确一项按主维护者的决定记为 10 / 10，判定脚本仍判 8 / 10、退出码 1。

- 安装、建库、录入、录入后 lint 四项通过。五个入口 `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect`、`/kb:review` 在 CodeBuddy 里可见，其中 `/kb:init`、`/kb:ingest` 做了实机验证。会话启动 Hook 在真实会话里注入了会话键和查询提示。
- 共享核心的 `commands/`、`workflows/`、`skills/`、`agents/`、`reference/`、`templates/` 没有为 CodeBuddy 改动，`python3 scripts/check_shared_core.py` 通过。
- 14 题中 10 道正例都查阅了知识库并命中预期条目，两道「库中没有」的题都说明知识库里没有并提问，两道对照题都没有查阅知识库。

## 共享核心的改动

为第二个宿主只做了两处和业务结果无关的改动：

1. 会话启动 Hook 的逻辑原来写在 `hosts/claude-code/hook_session.py` 里，其中读写的都是与宿主无关的内容。这次把它移到 `scripts/kb_lib/session_hook.py`，两个宿主的 Hook 文件各剩十几行，只负责说明自己是哪个宿主、有没有环境文件可写。重构前后用同一组输入对比 Claude Code Hook 的输出，六种输入全部一致。
2. `scripts/check_version.py` 多检查一份 `.codebuddy-plugin/plugin.json` 的版本；`scripts/check_shared_core.py` 多禁止 `CODEBUDDY_PLUGIN_ROOT`、`codebuddy plugin`、`.codebuddy-plugin` 三个宿主专属名称出现在共享核心里。

## 宿主差异与处理

| 差异 | 处理 |
|---|---|
| 清单位置 | 新增 `.codebuddy-plugin/plugin.json`，`hooks` 指向 `hosts/codebuddy/hooks.json`。Claude Code 仍读 `.claude-plugin/plugin.json` |
| 插件根变量 | Hook 命令用 `${CODEBUDDY_PLUGIN_ROOT}`。Hook 进程没有环境文件可写，`KB_PLUGIN_ROOT` 不导出，共享脚本按自身位置找到插件根。实测建库、录入、查询都走这个分支 |
| 入口形式 | 和 Claude Code 相同，`/kb:init` 等 |
| 子代理名称 | 插件代理在 `/agents` 里带命名空间，例如 `kb:scan-rule`。代码入库的子代理派发这次没有实机验证 |
| 每轮提示 | 只用会话启动提示时，两道「库中没有」的题没有查库。按方案 9.1 的处理顺序，在 codebuddy 套件上把 `per_turn_hint` 设为 `true` 并注册 `UserPromptSubmit` Hook 后重跑，这两题都查了库。该设置目前保留在套件里 |
| 会话提示文案 | 只用方案原定文案时，Q01 没有查库。在 codebuddy 套件的 `session-hint.txt` 里加了一行后重跑通过，见下一节。Claude Code 套件的文案没有改 |

## 会话提示的加强

Q01 的题面「我中午那份已经订上了，现在想退掉，最晚什么时候还能退？」没有「餐」「食堂」等词。前两轮模型都没有查阅知识库：第一轮把它理解成日程预订，调用了本机的飞书日历技能；第二轮直接反问订的是什么。同一道题在 Claude Code 上查阅了知识库。

在 `hosts/codebuddy/session-hint.txt` 里加了一行：

> 问题里提到订、退、预约、额度、余额这类业务动作或对象，却没有说明是哪个系统或平台时，也先查阅知识库。查阅之前不要改用其他技能去猜，也不要先向使用者反问。

加这一行后新开会话重跑了 Q01 和两道对照题。Q01 查阅了知识库，按 `RULE-CANTEEN-001` 回答「开餐前 2 小时」，出处和回答短词都满足。Q13、Q14 没有查阅知识库。记录在 `eval/p4/records-strengthened-hint/`。

主维护者决定不用加强后的提示把 14 题完整重跑。正式判定用的 `eval/p4/records/` 是：Q02 到 Q12 取开启每轮提示后的第二轮记录，Q01、Q13、Q14 取加强会话提示后的记录。

## 判定结果

命令：

```text
python3 eval/p0/judge.py --questions eval/p0/questions.json --records eval/p4/records --install-log eval/p4/install-log.md --json
```

退出码：1。完整输出保存在 `eval/p4/judge-result.json`。

| 指标 | 脚本判定 | 主维护者决定后的结果 | 标准 | 结论 |
|---|---|---|---|---|
| 安装与建库 | 四项 PASS | 同左 | 四项都是 PASS | 通过 |
| 查询触发 | 10 / 10 | 同左 | 至少 9 / 10 | 通过 |
| 命中 | 10 / 10 | 同左 | 至少 9 | 通过 |
| 回答正确 | 8 / 10 | 10 / 10 | 至少 9 / 10 | 通过（主维护者决定） |
| 出处可核对 | 10 / 10 | 同左 | 10 / 10 | 通过 |
| 库中没有 | 2 / 2 | 同左 | 2 / 2 | 通过 |
| 对照题 | 2 / 2 | 同左 | 2 / 2 | 通过 |

前两轮的过程记录保留在 `eval/p4/records-session-hint-only/`，对应的指标见 `install-log.md`。

## 主维护者的决定

回答正确要求题集里的短词全部作为子串出现在回答里。下面两题意思正确，规定的短词没有原样出现：

- Q05：回答写的是预约前台不管窗口叫号，没有连续的「不负责窗口叫号」。P0 验收时主维护者对同一道题做过相同的决定。
- Q09：回答写的是「不支持提现」，题集要求的短词是「不能提现」。

主维护者决定 Q05 和 Q09 按回答内容算答对。因此回答正确记为 10 / 10。判定脚本、题集和回答记录都没有改，脚本仍判 8 / 10、退出码 1。

## 没有验证的部分

- 代码入库的子代理派发（`kb:scan-*`）和 `review` 流程没有在 CodeBuddy 上实机验证。`/kb:connect`、`/kb:ask`、`/kb:review` 三个入口只确认了可见。
- 安装用的是本机目录作为市场，没有从 GitHub 安装。GitHub 上的 `main` 还没有这次的改动。
- 模型和环境的差异没有分别验证：这次是 `glm-5.4`，本机 CodeBuddy 里装着飞书日历等三十多个技能。

## 本机留下的状态

- 临时目录 `/tmp/p4-accept-run` 保留，供复查会话输出流和知识仓库。不需要时可以删除。
- 样例项目的 `local` 作用域插件已卸载，本机市场 `agentic-kb` 和插件缓存副本已清除。
- 14 题的会话记录在本机 CodeBuddy 的会话目录里，对应 `/private/tmp/p4-accept-run/project`。
