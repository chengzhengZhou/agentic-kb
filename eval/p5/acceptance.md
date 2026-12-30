# P5 宿主扩张验收记录（Cursor）

日期：2026-12-30

这次验收把 P0 的同一套题集放到第三个宿主 Cursor 上重跑。题集是 `eval/p0/questions.json`，判定脚本是 `eval/p0/judge.py`，题面没有改。宿主是 Cursor 桌面 `3.36.19` 和官方 CLI `2026.12.23-045d656`。宿主适配的代码基于 `c64b6d2a` 加本次未提交的改动。安装、建库、录入和 14 题的执行过程见 `eval/p5/install-log.md`。

方案 P4 的标准是：同一套验收在更多宿主通过，共享核心没有为它改代码。CodeBuddy 的记录在 `eval/p4/`。这次 Cursor 的材料放在 `eval/p5/`。

## 结论

**Cursor 宿主扩张验收通过。** 回答正确一项按主维护者的决定记为 10 / 10，判定脚本仍判 8 / 10、退出码 1。

- 安装、建库、录入、录入后 lint 四项通过。本地复制安装后，不带 `--plugin-dir` 的会话能看到启动提示和 `kb_session_id`。`/kb-init`、`/kb-ingest` 做了实机验证。
- 共享核心的 `commands/`、`workflows/`、`skills/`、`agents/`、`reference/`、`templates/` 没有为 Cursor 改动，`python3 scripts/check_shared_core.py` 通过。
- 14 题中 10 道正例都查阅了知识库并命中预期条目，两道「库中没有」的题都说明知识库里没有并提问，两道对照题都没有查阅知识库。

## 共享核心的改动

为这个宿主，共享核心目录没有改。和业务结果无关的检查脚本有两处：

1. `scripts/check_version.py` 检查各宿主清单和 marketplace 的版本，因此也会读到 `.cursor-plugin/`。
2. `scripts/check_shared_core.py` 多禁止 `CURSOR_PLUGIN_ROOT`、`.cursor-plugin`、`/kb-` 出现在共享核心里。

会话启动 Hook 的公共逻辑已经在 `scripts/kb_lib/session_hook.py`。Cursor 套件里的 `hosts/cursor/hook_session.py` 只负责把 `sessionStart` 的输入输出译成共享正文。

## 宿主差异与处理

| 差异 | 处理 |
|---|---|
| 清单位置 | 新增 `.cursor-plugin/plugin.json`，`hooks` 指向 `hosts/cursor/hooks.json`。Claude Code 仍读 `.claude-plugin/plugin.json`，CodeBuddy 仍读 `.codebuddy-plugin/plugin.json` |
| 入口形式 | Cursor 插件命令按文件名暴露。五个公开入口投影成技能 `/kb-init`、`/kb-ingest`、`/kb-ask`、`/kb-connect`、`/kb-review`。清单的 `commands` 指向空目录 `hosts/cursor/empty-commands` |
| 插件根变量 | Hook 输出 `env.KB_PLUGIN_ROOT`。实测无界面会话的 Shell 读不到这个变量。建库、录入和 14 题都由外层导出 `KB_PLUGIN_ROOT`。不导出时，模型会改用本机 Claude Code 插件缓存里的 `0.3.0` |
| 安装方式 | Cursor CLI 的市场添加只接受 git URL。GitHub `main` 还没有这次的清单，所以安装用的是 `~/.cursor/plugins/local/kb` 的目录副本 |
| 每轮提示 | `per_turn_hint` 保持 `false`。只用会话启动提示时，查询触发是 10 / 10，方案 9.1 的加强步骤没有启用 |
| 会话提示文案 | 沿用方案原定三行，没有加句。Q01 查阅了知识库 |

## 判定结果

命令：

```text
python3 eval/p0/judge.py --questions eval/p0/questions.json --records eval/p5/records --install-log eval/p5/install-log.md --json
```

退出码：1。完整输出保存在 `eval/p5/judge-result.json`。

| 指标 | 脚本判定 | 主维护者决定后的结果 | 标准 | 结论 |
|---|---|---|---|---|
| 安装与建库 | 四项 PASS | 同左 | 四项都是 PASS | 通过 |
| 查询触发 | 10 / 10 | 同左 | 至少 9 / 10 | 通过 |
| 命中 | 10 / 10 | 同左 | 至少 9 | 通过 |
| 回答正确 | 8 / 10 | 10 / 10 | 至少 9 / 10 | 通过（主维护者决定） |
| 出处可核对 | 10 / 10 | 同左 | 10 / 10 | 通过 |
| 库中没有 | 2 / 2 | 同左 | 2 / 2 | 通过 |
| 对照题 | 2 / 2 | 同左 | 2 / 2 | 通过 |

查询触发、命中、出处、负例、对照题都达到了各自的数字。Q01 到 Q12 都查阅了知识库，固定提交是 `17a68647727d`。Q13 和 Q14 没有查阅。Q11 和 Q12 都说明知识库里没有，并在回答正文里向使用者提问。

## 主维护者的决定

回答正确要求题集里的短词全部作为子串出现在回答里。下面两题意思正确，规定的短词没有原样出现：

- Q05：回答含有「受理窗口预约」，没有连续的「不负责窗口叫号」。回答写的是厨房出餐台按窗口叫号，预约前台管窗口预约和退餐。P0 和 P4 验收时，主维护者对同一道题做过按回答内容算答对的决定。
- Q06：回答没有连续的「预约前台创建」。原文是「预约前台在住户用有效餐卡提交窗口预约后创建预约单」，并写明厨房出餐台只能把状态改成已取餐或爽约。P0 验收时主维护者对同一道题做过相同的决定。

主维护者决定 Q05 和 Q06 按回答内容算答对。因此回答正确记为 10 / 10。判定脚本、题集和回答记录都没有改，脚本仍判 8 / 10、退出码 1。

## 没有验证的部分

- 代码入库的子代理派发（`kb:scan-*`）和 `review` 流程没有在 Cursor 上实机验证。`/kb-ask`、`/kb-connect`、`/kb-review` 三个入口这次没有单独跑通。
- 安装用的是本机目录副本，没有从 GitHub 安装。GitHub 上的 `main` 还没有这次的改动。
- 无界面上下文列举看到了 `kb-query`、`kb-feedback`、`kb-scan`。带 `disable-model-invocation` 的五个公开入口没有出现在那次列举里；直接发送 `/kb-init` 和 `/kb-ingest` 可以执行。
- 模型和环境的差异没有分别验证：会话记录里的模型名是 `Auto`。本机 Cursor 还能读到 Claude Code 已安装的 `kb` 0.3.0 技能。
- Cursor 桌面里的 Plugins 界面这次没有点选安装，验收走的是 CLI 和本地插件目录。

## 本机留下的状态

- 临时目录 `/tmp/p5-accept-run` 保留，供复查会话输出流和知识仓库。不需要时可以删除。探测目录 `/tmp/p5-accept-probe` 也还在。
- `~/.cursor/plugins/local/kb` 已删除。
- 14 题使用隔离的 `KB_HOME=/tmp/p5-accept-run/kb-home`。本机 `~/.kb/sessions` 没有被这次跑题写入。
- 验收用的 `git daemon` 已关掉。
