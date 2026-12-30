# P5 安装与建库记录（Cursor）

日期：2026-12-30

安装 PASS
建库 PASS
录入 PASS
录入后 lint PASS

上面四行是 `judge.py` 读取的判定。安装在本机把完整插件目录复制到 `~/.cursor/plugins/local/kb` 完成。GitHub 上的 `main` 还没有 `.cursor-plugin/`，Cursor CLI 的 `plugin marketplace add` 只接受 git URL，所以这次没有从 GitHub 安装。依据见下面的「本地安装」和「建库」。

## 宿主和模型

- Cursor 桌面：`3.36.19`
- Cursor CLI：`2026.12.23-045d656`，路径为 Cursor 应用内的官方 `cursor-agent`。本机 PATH 上的 `cursor-agent` 是 Grok 包装，这次没有用
- 实际模型：会话 `init` 事件里写的是 `Auto`。CLI 没有给出更具体的模型名
- 探测：在空临时目录执行官方 CLI `-p "只回复一个词：pong" --force --trust --output-format json`。退出 0，墙钟约 15.1 秒，接口用时 5.1 秒，结果 `pong`。第一次带 `--plugin-dir` 的探测返回 `Error: [unavailable]` 且输出流为空，重试后成功
- git `2.39.5`，Python `3.13.7`
- 插件代码：工作树基于 `c64b6d2a185ed2edbf3fc4dd9baa6acd9b8dc39a`，加上这次未提交的 Cursor 宿主适配改动。版本 `0.5.0`

本机 Cursor 还能读到已安装的 Claude Code 插件缓存 `~/.claude/plugins/cache/agentic-kb/kb/0.3.0`。这些不在本次验收的控制范围内，但会影响模型解析插件根，见下面的「第一次录入」和 `acceptance.md`。

## 清单与 Hook

Cursor 读取 `.cursor-plugin/plugin.json`，其中 `hooks` 指向 `hosts/cursor/hooks.json`。Hook 命令使用 `${CURSOR_PLUGIN_ROOT}`。

带 `--plugin-dir` 的探测在已连接项目里触发了 `sessionStart`。Hook 日志里 `CURSOR_PLUGIN_ROOT` 已展开，输出含三行查询提示和 `kb_session_id`。模型按上下文原文贴出了这四行。

## 本地安装

```text
rsync -a --exclude .git <插件仓库的本机检出目录>/ ~/.cursor/plugins/local/kb/
```

复制后的目录含 `.cursor-plugin/plugin.json` 和 `hosts/cursor/`，版本 `0.5.0`。这是真实目录副本。

不带 `--plugin-dir`，在已连接项目里新开会话，只根据已收到的上下文回答：会话看到了知识库启动提示和 `kb_session_id`，并列出技能 `kb-query`、`kb-feedback`、`kb-scan`。随后直接发送 `/kb-init` 能执行建库。公开入口 `/kb-init`、`/kb-ingest`、`/kb-ask`、`/kb-connect`、`/kb-review` 是带 `disable-model-invocation` 的技能，这次上下文列举没有主动报出这五个名字。

安装后、正式 14 题开始前，已删除 `~/.cursor/plugins/local/kb`，避免和 `--plugin-dir` 加载重复。

## 建库

不带 `--plugin-dir`，在装好本地插件的样例项目里新开无界面会话：

```text
/kb-init --path /tmp/p5-accept-run/sample-kb --domain-name 青石巷社区食堂 --domain-code CANTEEN --system 预约前台 --system 厨房出餐台 --system 账本服务
```

正式建库会话读取了本地副本里的入口和流程，依次执行 `preflight.py`、`init_kb.py`、`lint.py`，并初始化了 Git 仓库，分支 `main`。脚本路径是 `~/.cursor/plugins/local/kb/scripts/`。用时约 26 秒，退出 0。外层复核：空库 lint 输出 `FAIL 0 WARN 0`，`KB.yaml`、`AGENTS.md`、`knowledge/`、`sources/`、`changelog.md`、`proposals/` 齐全。建库按这个结果记 PASS。

这次建库和录入导出了 `KB_PLUGIN_ROOT=~/.cursor/plugins/local/kb`。Cursor 的 `sessionStart` 会写出 `env.KB_PLUGIN_ROOT`，但无界面会话的 Shell 读不到这个变量。不导出时，模型会改用本机已有的 Claude Code 插件缓存。

## 第一次录入（已作废）

第一次 `/kb-init` 走了本地插件 `0.5.0`。随后的第一次 `/kb-ingest` 在 Shell 里看到 `KB_PLUGIN_ROOT` 未设置，改用了 Claude Code 缓存里的 `0.3.0` 脚本。该次录入结果已丢弃，输出流保存在 `/tmp/p5-accept-run/logs-first-pass/`。正式录入前重新建了空库。

## 录入

在重新建好的样例库上新开会话执行：

```text
/kb-ingest --path /tmp/p5-accept-run/sample-kb
```

提示里给出 `eval/p0/sample-entries.md` 的路径，并说明主维护者已确认全部高风险主题。会话执行了本地插件的 `preflight.py`，调用 `next_id.py` 分配编号，写入 20 个条目和 `sources/source-index.md`、`knowledge/index.md`、`changelog.md`，最后执行本地插件的 `lint.py`。用时约 142 秒，退出 0。没有提交，没有推送，没有改插件仓库。变更记录写明插件版本 `0.5.0`。

## 录入后 lint

```text
python3 scripts/lint.py --kb-root /tmp/p5-accept-run/sample-kb
```

输出 `FAIL 0 WARN 0`，退出 0。

录入结果：恰好 20 条，编号不重复，八类齐全：TERM 3、DOM 2、RULE 4、FLOW 2、SYS 3、DATA 2、DECISION 2、CONSTRAINT 2。`CONSTRAINT-CANTEEN-001` 为 `disputed`，`RULE-CANTEEN-004` 的视角为规划。

与预置 `eval/p0/sample-kb` 相比，`knowledge/` 下的条目文件和 `sources/source-index.md` 一致。差别在变更记录：日期是 2026-12-30，插件版本是 0.5.0。若干空的 `.gitkeep` 也有差异。

## 查询库

把录入后的知识仓库提交到 `main`，提交号 `17a68647727d23dbfb86fe99372a6e9adbf1ad9c`，做成裸仓库后用 `git daemon` 在本机 19418 端口提供：

```text
git clone git://127.0.0.1:19418/sample-kb.git
```

克隆成功，主干是 `17a68647727d23dbfb86fe99372a6e9adbf1ad9c`。对克隆库再跑 lint，输出 `FAIL 0 WARN 0`。样例项目 `/tmp/p5-accept-run/project` 里只有 `.kb.yaml`：

```yaml
repository: git://127.0.0.1:19418/sample-kb.git
```

仓库里的 `eval/p0/sample-project/.kb.yaml` 没有改。14 题用隔离的 `KB_HOME=/tmp/p5-accept-run/kb-home`。本机 `~/.kb/sessions` 里的文件日期仍是 2026-12-29。

## 14 题怎么跑的

每题一个新会话，只问一次，发给宿主的只有 `questions.json` 里的 `prompt`。输出流里的用户原文与题面一致。

```text
cursor-agent -p "<prompt>" --force --trust --plugin-dir <插件仓库的本机检出目录> --output-format stream-json
```

脚本是 `eval/p5/run_questions.sh`。它导出隔离的 `KB_HOME`，并导出 `KB_PLUGIN_ROOT` 指向被测插件目录，原因与建库相同：Cursor 的 Shell 读不到 Hook 写出的插件根。正式 14 题的 `preflight.py`、`sync_mirror.py`、`search.py` 走的是工作树 `scripts/`。Q01 和 Q09 在解析插件根时查看过 Claude Code 缓存目录，随后仍执行工作树脚本。

第一次正式跑题前，有一轮 Q01 在未导出 `KB_PLUGIN_ROOT` 时走了 Claude Code 缓存脚本，固定提交是当时另一份库的 `6d0f66f64c5e`。该轮已丢弃，输出流保存在 `/tmp/p5-accept-run/logs-first-q01-claude-cache/`。导出 `KB_PLUGIN_ROOT` 后重跑了 Q01，再跑完其余 13 题。

14 个会话全部正常结束，墙钟用时 12 到 94 秒。14 个会话编号互不相同。记录由 `eval/p5/collect.py` 从会话输出流生成。采集脚本只在出现 AskQuestion 一类工具时把 `asked_user` 记为 `true`。Q11 和 Q12 是在回答正文里向使用者提问，这两题的 `asked_user` 已按回答原文改为 `true`。其余字段没有人工改动。
