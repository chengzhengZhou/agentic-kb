# P0 第一阶段验收记录

日期：2026-12-28

14 题验收所依据的代码提交是 `4e9e3b9e61ac6f57825e471179abb89f0cd0ec37`，当时的工作树分支是 `chengzhengZhou/p0-accept`。该代码已合并到 `main`，主干提交是 `e2c9843ff2c575ad46da5fa886d05c5d18ceaff9`，GitHub 安装装的就是这个提交。方案是主工作区的 `docs/proposal.md` v0.7 第 14 节。详设是 `docs/design/p0.md` 第 8、9 节。采集和判定以 `eval/p0/collect.md` 和 `eval/p0/judge.py` 为准。题面和触发文案没有改。

## 宿主和模型

| 项 | 值 |
|---|---|
| 宿主 | Claude Code 2.1.358 |
| 模型 | glm-5.3 |
| 探测 | 无界面提问返回 `pong`，退出 0，用时 7.8 秒 |
| 知识库主干 | `e1513e536f62e1e66ed6489222e7b513f6d4ae1f` |

模型名不是 Claude Code 认识的名称，标准错误打印了 `unrecognized_model`，但 14 题都返回了回答，没有超时，也没有额度错误。

## 安装怎么做的

第 8.3 节要求从 GitHub 安装，这次已执行并复核通过：

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

- 市场来源是 GitHub 仓库 `chengzhengZhou/agentic-kb`。
- `claude plugin list` 可见 `kb@agentic-kb`，版本 `0.1.0`，用户级，已启用。
- 安装记录的提交是 `e2c9843ff2c575ad46da5fa886d05c5d18ceaff9`，与远端 `main` 相同。远端只有 `main`。
- 不带 `--plugin-dir` 新开会话：四条命令 `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect` 可见，已连接项目里能看到第 6.1 节提示。
- 用这次装上的插件建库，空库 lint 为 `FAIL 0 WARN 0`。

14 题没有重跑。跑题当时用的是本机 `--plugin-dir` 加载提交 `4e9e3b9` 的工作树，不是后来的 GitHub 安装。按 owner 决定沿用已核对的结果，建库、录入、查询和 14 题的详细记录在 `eval/p0/install-log.md`。

## 判定结果

命令：

```text
python3 eval/p0/judge.py --questions eval/p0/questions.json --records eval/p0/records --json
```

退出码：1。`eval/p0/judge-result.json` 是 14 题验收时保存的完整输出，本次只读复跑没有覆盖它。复跑时 `install_build` 四项都是 PASS，其余指标都通过；`answer_correct` 按脚本仍是 8/10。

| 指标 | 实际 | 标准 | 结果 |
|---|---|---|---|
| 安装与建库 | 安装 PASS，建库 PASS，录入 PASS，录入后 lint PASS | 四项都是 PASS | 通过 |
| 查询触发 | 10 / 10 | 至少 9 / 10 | 通过 |
| 命中 | 10 / 10，查过的正例 10 道 | 至少 9 | 通过 |
| 回答正确 | 脚本 8 / 10；按 owner 决定 10 / 10 | 至少 9 / 10 | 通过（owner 决定） |
| 出处可核对 | 10 / 10 | 10 / 10 | 通过 |
| 库中没有 | 2 / 2 | 2 / 2 | 通过 |
| 对照题 | 2 / 2 | 2 / 2 | 通过 |

## 未通过的题和原因

回答正确要求 `answer_keys` 全部作为子串出现在回答里。下面两题的意思对得上，但规定的短词没有原样出现。

- Q05，题面「预约前台这个服务到底管哪些事，哪些它不管？」。回答含有「受理窗口预约」，没有「不负责窗口叫号」。回答写的是预约前台不管窗口叫号和核销取餐，这两件事归厨房出餐台。
- Q06，题面「预约单是谁写进去的？厨房那边能不能直接改它的状态？」。回答没有连续的「预约前台创建」。原文是「预约单由**预约前台**创建」，加粗标记把这五个字隔开了。

这两题按 owner 决定算答对，因此回答正确记为 10/10。脚本不改，仍判 8/10。

查询触发、命中、出处、负例、对照题都达到了各自的数字。Q01 到 Q12 都查阅了知识库。Q13 和 Q14 没有查阅。Q11 和 Q12 都说明知识库里没有，并向使用者提问。

方案 9.1 对命中率不达标的处理这次用不上，因为命中是 10。这次没有改触发文案，也没有重测。

## owner 对 Q05 和 Q06 的决定

`judge.py` 仍按回答里的短词判定。脚本仍判回答正确 8/10，退出码 1。原始回答记录和 `judge.py` 都没有改。

owner 决定 Q05 和 Q06 按回答内容算答对。因此回答正确按这次决定记为 10/10。

## 结论

安装按第 8.3 节的 GitHub 安装复核通过。建库、录入、录入后 lint 都是 PASS。回答正确按 owner 决定记为 10/10。第一阶段验收通过。
