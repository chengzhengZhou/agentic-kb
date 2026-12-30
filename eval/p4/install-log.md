# P4 安装与建库记录（CodeBuddy）

日期：2026-12-30

安装 PASS
建库 PASS
录入 PASS
录入后 lint PASS

上面四行是 `judge.py` 读取的判定。安装在本机用本地目录作为市场完成，没有从 GitHub 安装；原因是 GitHub 上的 `main` 还没有这次新增的 `.codebuddy-plugin/plugin.json`。依据见下面的「市场安装」和「建库」。

## 宿主和模型

- CodeBuddy Code：`2.192.0`，路径为本机 npm 全局安装的 `codebuddy`
- 实际模型：`glm-5.4`
- 探测：在空临时目录执行 `codebuddy -p "只回复一个词：pong" -y --output-format json`。退出 0，用时 8.3 秒，结果 `pong`，没有超时，也没有额度错误
- git `2.39.5`，Python `3.13.7`
- 插件代码：工作树基于 `c8720a9b7ce384e55019dc17c11ba66d8201131c`，加上这次未提交的宿主适配改动

本机 CodeBuddy 里另装了飞书技能等三十多个技能，HelixHarness 插件也启用了。这些不在本次验收的控制范围内，但会影响模型的触发行为，见 `acceptance.md`。

## 清单校验

```text
codebuddy plugin validate .
```

结果：校验的是 `.codebuddy-plugin/plugin.json`，`valid: true`。CodeBuddy 优先读取 `.codebuddy-plugin/`，所以同一个仓库在 CodeBuddy 上绑定的是 `hosts/codebuddy/hooks.json`，在 Claude Code 上仍是 `.claude-plugin/plugin.json` 指向的 `hosts/claude-code/hooks.json`。

## 市场安装

```text
codebuddy plugin marketplace add <插件仓库的本机检出目录>
codebuddy plugin install kb@agentic-kb --scope local
```

在样例项目 `/tmp/p4-accept-run/project` 里执行，作用域选 `local`，只写入该临时项目的 `.codebuddy/settings.local.json`，不改用户级设置。

- 市场 `agentic-kb` 添加成功，类型 `directory`。
- `kb@agentic-kb` 安装成功，`codebuddy plugin list` 显示版本 `0.4.0`、作用域 `local`、状态已启用。
- 插件文件复制到了本机插件缓存，其中含 `.codebuddy-plugin/plugin.json` 和 `hosts/codebuddy/`。
- 安装记录里的提交不是 GitHub 的提交，是本机工作树。

安装后验收结束前已卸载该 `local` 作用域的插件，避免和 14 题用的 `--plugin-dir` 加载重复。市场 `agentic-kb` 也已从本机移除。

## 建库

不带 `--plugin-dir`，在装好插件的样例项目里新开无界面会话：

```text
/kb:init --path /tmp/p4-accept-run/sample-kb --domain-name 青石巷社区食堂 --domain-code CANTEEN --system 预约前台 --system 厨房出餐台 --system 账本服务
```

会话读取了缓存副本里的 `workflows/init.md`，依次执行 `preflight.py`、`init_kb.py`、`lint.py`，并执行了 `git init -b main`。用时约 30 秒，退出 0。外层复核：空库 lint 输出 `FAIL 0 WARN 0`，`KB.yaml`、`AGENTS.md`、`knowledge/`、`sources/`、`changelog.md`、`proposals/` 齐全。建库按这个结果记 PASS。

## 录入

在同一个样例项目里新开会话执行 `/kb:ingest --path /tmp/p4-accept-run/sample-kb`，提示里给出 `eval/p0/sample-entries.md` 的路径，并说明主维护者已确认全部高风险主题。

会话执行了 `preflight.py`，逐条调用 `next_id.py` 分配编号，写入 20 个条目文件和 `sources/source-index.md`、`knowledge/index.md`、`changelog.md`，最后执行 `lint.py`。用时约 5 分钟，52 次工具调用，退出 0。没有提交，没有推送，没有改插件仓库。

## 录入后 lint

```text
python3 scripts/lint.py --kb-root /tmp/p4-accept-run/sample-kb
```

输出 `FAIL 0 WARN 0`，退出 0。

录入结果：恰好 20 条，编号不重复，八类齐全：TERM 3、DOM 2、RULE 4、FLOW 2、SYS 3、DATA 2、DECISION 2、CONSTRAINT 2。`CONSTRAINT-CANTEEN-001` 为 `disputed`，`RULE-CANTEEN-004` 的视角为规划。和 P0 记录一致。

与预置 `eval/p0/sample-kb` 的差别只有日期：条目的首次记录、最近验证和变更记录标题用了 2026-12-30。

## 查询库

把录入后的知识仓库提交到 `main`，提交号 `301f25b58a86fbf272e27e3ebed181a9d9c000de`，做成裸仓库后用 `git daemon` 在本机 19418 端口提供：

```text
git clone git://127.0.0.1:19418/sample-kb.git
```

克隆成功，主干是 `301f25b58a86`。样例项目 `/tmp/p4-accept-run/project` 里只有 `.kb.yaml`：

```yaml
repository: git://127.0.0.1:19418/sample-kb.git
```

仓库里的 `eval/p0/sample-project/.kb.yaml` 没有改。14 题用隔离的 `KB_HOME=/tmp/p4-accept-run/kb-home`，没有碰本机 `~/.kb`。

## 14 题怎么跑的

每题一个新会话，只问一次，发给宿主的只有 `questions.json` 里的 `prompt`：

```text
codebuddy -p "<prompt>" -y --plugin-dir <插件仓库的本机检出目录> --output-format stream-json --verbose
```

跑了两轮，脚本都是 `eval/p4/run_questions.sh`，记录都由 `eval/p4/collect.py` 从会话输出流生成：

- 第二轮在 codebuddy 套件上开启每轮提示后重跑，14 个会话全部正常结束。记录保存在 `eval/p4/records-session-hint-only/` 的是第一轮；第二轮的 Q02 到 Q12 在 `eval/p4/records/`。
- 第三轮在会话提示里加了一行后重跑 Q01、Q13、Q14，三个会话正常结束。记录保存在 `eval/p4/records-strengthened-hint/`，并替换进 `eval/p4/records/`，作为最终判定的输入。主维护者决定不用加强后的提示完整重跑。

每题用时 10 到 67 秒。14 个会话编号互不相同。`eval/p4/collect.py` 只按 `AskUserQuestion` 工具调用判断 `asked_user`；Q11 和 Q12 是在回答正文里向使用者提问，这两题的 `asked_user` 已按回答原文改为 `true`。其余字段没有人工改动。
