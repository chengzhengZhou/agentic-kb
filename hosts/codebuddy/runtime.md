# CodeBuddy 运行时

共享核心只写逻辑动作。本宿主映射如下：

| 逻辑动作 | CodeBuddy |
|---|---|
| 读文件 | Read |
| 写文件 | Write 或 Edit |
| 执行命令 | Bash |
| 问用户 | AskUserQuestion |
| 派发子代理 | Agent，`subagent_type` 取插件命名空间下的代理名，例如 `kb:scan-rule` |

入口以 `/kb:init` 形式注册，和 Claude Code 相同。技能 `kb-query`、`kb-feedback`、`kb-scan` 由宿主原生发现。

1. 插件清单是 `.codebuddy-plugin/plugin.json`，其中的 `hooks` 指向本目录的 `hooks.json`。CodeBuddy 优先读取 `.codebuddy-plugin/`，所以同一个仓库装到两个宿主上，各自绑定自己的会话启动 Hook。
2. Hook 命令里的 `${CODEBUDDY_PLUGIN_ROOT}` 由宿主展开为插件安装目录。
3. CodeBuddy 的 Hook 进程没有环境文件可写，`KB_PLUGIN_ROOT` 不会被导出。共享脚本按自身位置向上找到含 `version-policy.json` 的目录作为插件根，命令和技能正文里的“未设置时用含 `version-policy.json` 的目录”就是这个分支。
4. 会话启动 Hook 的输入含 `session_id`、`cwd`、`hook_event_name`、`source`，取值 `startup`、`resume`、`clear`、`compact`；输出 `hookSpecificOutput.additionalContext`。和 Claude Code 一致。
5. 本宿主开启每轮提示：`capabilities.json` 的 `per_turn_hint` 为 `true`，`hooks.json` 注册了 `UserPromptSubmit`，每轮注入 `turn-hint.txt` 的一行。原因见 `eval/p4/acceptance.md`：只用会话启动提示时，两道「库中没有」的题没有查库。Claude Code 套件没有开启。

入口参数原样放在 `$ARGUMENTS`。宿主命令名见 `command-projection.json`。
