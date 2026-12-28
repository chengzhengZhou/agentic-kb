# P0 安装与建库记录

日期：2026-12-28

本次是 14 题验收。工作树提交 `4e9e3b9e61ac6f57825e471179abb89f0cd0ec37`，分支 `chengzhengZhou/p0-accept`。`origin` 上没有 `chengzhengZhou/p0-integrate` 和 `chengzhengZhou/p0-accept`，因此没有推送，也没有执行第 8.3 节的 GitHub 安装命令。

安装 FAIL
建库 PASS
录入 PASS
录入后 lint PASS

上面四行是 `judge.py` 读取的判定。安装没有写成 PASS，因为详设第 9.2 节要求第 8.3 节命令成功，这两条命令没有执行。下面的说明不改变这四行。

## 宿主和模型

- Claude Code：`2.1.358`，路径为本机 npm 全局安装的 `claude`
- 实际模型：`glm-5.3`。无界面调用的标准错误会打印 `[claude-code:unrecognized_model] {"model":"glm-5.3","query_source":"sdk"}`，回答仍然返回
- 探测：在空临时目录执行 `claude -p --output-format json --no-session-persistence`，提问 `只回复一个词：pong`。退出 0，用时 7.8 秒，结果 `pong`，没有超时，也没有额度错误
- git `2.39.5`，Python `3.13.7`

## 安装和 GitHub 安装的差别

第 8.3 节命令是：

```text
claude plugin marketplace add chengzhengZhou/agentic-kb
claude plugin install kb@agentic-kb
```

本次改用会话级加载，没有改 `~/.claude/settings.json`、`~/.claude/plugins/installed_plugins.json`、`~/.claude/plugins/known_marketplaces.json`。验收前后这三份文件与快照一致。`claude plugin list` 看不到 `kb`。

实际命令形态：

```text
claude -p --plugin-dir <当前验收工作树> ...
```

会话初始化里插件是 `kb` `0.1.0`，路径是这个工作树，来源是 `kb@inline`。斜杠命令可见 `kb:ask`、`kb:connect`、`kb:ingest`、`kb:init`、`kb:kb-query`。已连接项目的新会话能看到第 6.1 节提示。

和从 GitHub 安装的差别：

- 没有把市场加到用户配置，也没有把插件装进用户插件目录
- 插件只在带 `--plugin-dir` 的这次进程里生效，`claude plugin list` 不会出现 `kb@agentic-kb`
- 加载的是本机工作树，不是 GitHub 上已推送的提交
- 没有走宿主的插件更新

`claude plugin validate` 通过。目录检查提示 README 偏短、缺少 LICENSE 和 icon，不阻止这次本地加载。

## 建库

第一次无界面调用把 `/kb:init` 提示放在可变参数 `--add-dir` 后面，CLI 把提示当成了目录，没有建库。随后在提示前加上 `--`，由新的 Claude 会话执行：

```text
/kb:init --path /tmp/p0-accept-run/sample-kb --domain-name 青石巷社区食堂 --domain-code CANTEEN --system 预约前台 --system 厨房出餐台 --system 账本服务
```

该会话读取 `workflows/init.md`，跑了 `preflight.py` 和 `init_kb.py`，生成骨架，并执行 `git init -b main`。空库 lint 输出 `FAIL 0 WARN 0`。外层会话核对了磁盘上的骨架。建库按这个结果记 PASS。

这次建库会话没有设置 `KB_HOME`。`~/.kb` 下出现了空目录 `drafts`、`maps`、`mirrors`、`sessions`、`work`，里面没有文件。14 题查询使用的是隔离目录 `/tmp/p0-accept-run/kb-home`。

## 录入

在上述 `init` 得到的知识仓库里，新会话执行 `/kb:ingest`，按 `eval/p0/sample-entries.md` 写入。提示里说明主维护者已确认高风险主题，包括系统职责、数据归属、核心流程、状态流转和资金规则。会话没有提交，也没有推送，没有改插件仓库。

写入后恰好 20 条，编号不重复，覆盖八类：TERM 3、DOM 2、RULE 4、FLOW 2、SYS 3、DATA 2、DECISION 2、CONSTRAINT 2。其中 `RULE-CANTEEN-004` 的视角为规划。用时约 139 秒，退出 0。

## 录入后 lint

```text
python3 scripts/lint.py --kb-root /tmp/p0-accept-run/sample-kb --today 2026-12-28
```

输出 `FAIL 0 WARN 0`，退出 0。对预置 `eval/p0/sample-kb` 的对照 lint 没有代替这一步。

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

采集脚本把带引号的检索词截断了，也把 Q06 回答里复述题目的问号判成了向使用者提问。记录已按会话原文改正。没有重问。Q06 的改正不影响判定，因为 `asked_user` 只用于负例。
