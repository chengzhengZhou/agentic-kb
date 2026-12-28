# P0 安装与建库记录

日期：2026-12-28

安装 PASS
建库 PASS
录入 PASS
录入后 lint PASS

上面四行是 `judge.py` 读取的判定。安装按第 8.3 节的 GitHub 安装记 PASS：`claude plugin marketplace add chengzhengZhou/agentic-kb` 和 `claude plugin install kb@agentic-kb` 都成功，`kb@agentic-kb` 已启用，装上的是远端 `main` 的提交 `e2c9843ff2c575ad46da5fa886d05c5d18ceaff9`。依据见下面的「GitHub 安装」和「用已安装插件建库」。

## 宿主和模型

- Claude Code：`2.1.358`，路径为本机 npm 全局安装的 `claude`
- 实际模型：`glm-5.3`。无界面调用的标准错误会打印 `[claude-code:unrecognized_model] {"model":"glm-5.3","query_source":"sdk"}`，回答仍然返回
- 探测：在空临时目录执行 `claude -p --output-format json --no-session-persistence`，提问 `只回复一个词：pong`。退出 0，用时 7.8 秒，结果 `pong`，没有超时，也没有额度错误
- git `2.39.5`，Python `3.13.7`

## GitHub 安装

第 8.3 节命令是：

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

执行结果：

- `claude plugin marketplace add chengzhengZhou/agentic-kb` 成功。市场 `agentic-kb` 的来源是 GitHub 仓库 `chengzhengZhou/agentic-kb`，本地市场目录在 `~/.claude/plugins/marketplaces/agentic-kb`。
- `claude plugin install kb@agentic-kb` 成功。插件文件在用户插件缓存 `~/.claude/plugins/cache/agentic-kb/kb/0.1.0`，`claude plugin list` 可见 `kb@agentic-kb`，版本 `0.1.0`，作用域是用户级，状态是已启用。
- 安装记录里的提交是 `e2c9843ff2c575ad46da5fa886d05c5d18ceaff9`。远端只有 `main`，`main` 就是这个提交。
- 插件来源是这次 GitHub 安装，不是本机工作树，也不是 `--plugin-dir` 的会话级加载。

安装后新开会话，不带 `--plugin-dir`：

- 四条命令 `/kb:init`、`/kb:ingest`、`/kb:ask`、`/kb:connect` 可见。
- 在已连接项目里能看到第 6.1 节提示。

## 用已安装插件建库

用这次装上的插件对空目录执行 `/kb:init` 建库，不带 `--plugin-dir`。骨架生成齐全，空库 lint 输出 `FAIL 0 WARN 0`。建库按这个结果记 PASS。

## 14 题当时的加载方式

14 题按 owner 决定不重跑，沿用已核对的结果。跑题当时用的是本机 `--plugin-dir` 加载验收工作树，提交是 `4e9e3b9e61ac6f57825e471179abb89f0cd0ec37`，会话里插件来源是 `kb@inline`，不是后来这次 GitHub 安装。下面的建库、录入和查询记录仍按当时实际发生的情况写。

## 建库（14 题验收时）

第一次无界面调用把 `/kb:init` 提示放在可变参数 `--add-dir` 后面，CLI 把提示当成了目录，没有建库。随后在提示前加上 `--`，由新的 Claude 会话执行：

```text
/kb:init --path /tmp/p0-accept-run/sample-kb --domain-name 青石巷社区食堂 --domain-code CANTEEN --system 预约前台 --system 厨房出餐台 --system 账本服务
```

该会话读取 `workflows/init.md`，跑了 `preflight.py` 和 `init_kb.py`，生成骨架，并执行 `git init -b main`。空库 lint 输出 `FAIL 0 WARN 0`。外层会话核对了磁盘上的骨架。建库按这个结果记 PASS。

这次建库会话没有设置 `KB_HOME`。`~/.kb` 下出现了空目录 `drafts`、`maps`、`mirrors`、`sessions`、`work`，里面没有文件。14 题查询使用的是隔离目录 `/tmp/p0-accept-run/kb-home`。

## 录入

在上述 `init` 得到的知识仓库里，新会话执行 `/kb:ingest`，按 `eval/p0/sample-entries.md` 写入。提示里说明主维护者已确认高风险主题，包括系统职责、数据归属、核心流程、状态流转和资金规则。会话没有提交，也没有推送，没有改插件仓库。

写入后恰好 20 条，编号不重复，覆盖八类：TERM 3、DOM 2、RULE 4、FLOW 2、SYS 3、DATA 2、DECISION 2、CONSTRAINT 2。其中 `RULE-CANTEEN-004` 的视角为规划。用时约 139 秒，退出 0。

这次没有重做录入。20 条和下面的录入后 lint 沿用此前已核对的结果。

## 录入后 lint

```text
python3 scripts/lint.py --kb-root /tmp/p0-accept-run/sample-kb --today 2026-12-28
```

输出 `FAIL 0 WARN 0`，退出 0。失败项为零。对预置 `eval/p0/sample-kb` 的对照 lint 没有代替这一步。

录入结果与预置 `eval/p0/sample-kb` 相比，除空的 `.gitkeep` 换行外，文件内容一致。

## 查询库

验收的人把录入后的知识仓库提交到主干 `main`，提交号 `e1513e536f62e1e66ed6489222e7b513f6d4ae1f`，说明是 `eval: 录入 P0 虚构食堂样例 20 条`。然后做成 `/tmp/p0-accept-run/git/sample-kb.git`，执行：

```text
git daemon --reuseaddr --export-all --base-path=/tmp/p0-accept-run/git --port=19418
git clone git://127.0.0.1:19418/sample-kb.git /tmp/p0-accept-run/cloned
```

克隆退出 0。克隆主干是 `e1513e536f62e1e66ed6489222e7b513f6d4ae1f`，能读到 20 条。对克隆库再跑 lint，输出 `FAIL 0 WARN 0`，退出 0。

样例项目只放在 `/tmp/p0-accept-run/project`，里面只有 `.kb.yaml`：

```yaml
repository: git://127.0.0.1:19418/sample-kb.git
```

仓库里的 `eval/p0/sample-project/.kb.yaml` 仍是 `repository: https://git.example.com/team/kb-sample.git`，没有提交这次本机修改。

## 14 题

每题一个新会话，只问一次。发给宿主的只有 `questions.json` 里的 `prompt`。Claude 会话记录核对过，14 题的用户原文都与题面完全一致，没有附加“请查知识库”。14 个会话编号互不相同。

采集脚本把带引号的检索词截断了，也把 Q06 回答里复述题面的问号判成了向使用者提问。记录已按会话原文改正。没有重问。Q06 的改正不影响判定，因为 `asked_user` 只用于负例。
