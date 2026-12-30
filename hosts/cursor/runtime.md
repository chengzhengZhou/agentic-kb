# Cursor 运行时

共享核心只写逻辑动作。本宿主映射如下：

| 逻辑动作 | Cursor |
|---|---|
| 读文件 | Read |
| 写文件 | Write 或 StrReplace |
| 执行命令 | Shell |
| 问用户 | AskQuestion |
| 派发子代理 | Task，`subagent_type` 取插件命名空间下的代理名，例如 `kb:scan-rule` |

技能 `kb-query`、`kb-feedback`、`kb-scan` 由宿主从插件 `skills/` 原生发现。公开入口不使用 `/kb:init`：Cursor 插件命令按文件名暴露，会变成 `/init` 这类易冲突的名字。本宿主把五个入口投影成技能 `/kb-init`、`/kb-ingest`、`/kb-ask`、`/kb-connect`、`/kb-review`。清单里的 `commands` 指向空目录 `hosts/cursor/empty-commands`：Cursor 把空数组当成未声明，仍会扫描仓库根上的 `commands/`。

1. 插件清单是 `.cursor-plugin/plugin.json`，其中的 `hooks` 指向本目录的 `hooks.json`。Cursor 读取 `.cursor-plugin/`，所以同一个仓库装到 Cursor 上绑定的是本目录的会话启动 Hook。
2. Hook 命令里的 `${CURSOR_PLUGIN_ROOT}` 由宿主展开为插件安装目录。
3. `sessionStart` 的输入含 `session_id` 或 `conversation_id`、`workspace_roots`、`hook_event_name`。本目录的 Hook 把它们译成共享正文使用的 `session_id`、`cwd`、`SessionStart`。
4. `sessionStart` 的输出使用 Cursor 的 `additional_context` 与 `env`。`env.KB_PLUGIN_ROOT` 只保证后续 Hook 能读到；共享脚本仍按自身位置找到含 `version-policy.json` 的插件根。
5. 本宿主默认不开启每轮提示：`capabilities.json` 的 `per_turn_hint` 为 `false`。需要时再登记 `beforeSubmitPrompt`，指向同一 `hook_session.py`。

入口参数取技能名之后的全部文本，对应共享命令正文里的 `$ARGUMENTS`。宿主命令名见 `command-projection.json`。
