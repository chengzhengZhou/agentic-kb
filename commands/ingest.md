---
description: 在知识仓库工作副本中手动录入、更正或确认条目。
argument-hint: "[--path <dir>]"
---

# ingest

读取并执行 `workflows/ingest.md`。

参数原样来自 `$ARGUMENTS`。可选 `--path <dir>`。未给 `--path` 时用当前工作目录。对话里给出新增、更正或确认。只接受手动输入。不提交，不推送。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

编排：

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则停止。
2. 确认目标路径为知识仓库根（存在 `KB.yaml`）。
3. 按 `workflows/ingest.md` 做手动录入。检索旧条目时执行 `python3 <plugin-root>/scripts/search.py --kb-root <dir> --query <text>`。新编号执行 `python3 <plugin-root>/scripts/next_id.py --kb-root <dir> --type <TYPE> --domain <CODE>`。
4. 执行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`，失败项清零。
5. 展示差异。写入主维护者的工作副本，不写本机镜像。不提交、不推送。
