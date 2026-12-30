---
description: 审核知识库的待审提案：列出、自动检查，按主维护者的决定落地或退回。仅主维护者使用。
argument-hint: "[list | check <提案编号> | decide <提案编号>]"
---

# review

读取并执行 `workflows/review.md`。

参数原样来自 `$ARGUMENTS`。`list` 列出待审提案；`check <提案编号>` 对一个提案做自动检查；`decide <提案编号>` 由主维护者给出决定后落地。未给参数时执行 `list`。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本 `review.py`、`lint.py`、`proposal.py`。

本入口只应由主维护者执行。P2 不校验身份，主干保护分支才是权限边界。

编排：

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则停止。
2. 确认当前目录是主维护者的知识仓库工作副本（存在 `KB.yaml` 和 `.git`）。
3. 执行 `python3 <plugin-root>/scripts/review.py list --work <dir> --json`，列出待审提案。
4. 对每个提案执行 `python3 <plugin-root>/scripts/review.py check --work <dir> --proposal <编号> --json`，把自动检查结果给主维护者看。
5. 请主维护者逐条给出决定。决定只能来自主维护者，不代答。
6. 落地按 `workflows/review.md` 执行：在工作副本里新建 `review/<提案编号>` 分支，执行 `review.py apply`，lint 失败项清零，提交后用推送选项发起合并请求。合并由主维护者在 GitLab 界面完成。
