---
description: 在知识仓库工作副本中入库：手动录入，或读取本地纯文本文件、飞书来源与代码仓库。
argument-hint: "[--path <dir>]"
---

# ingest

读取并执行 `workflows/ingest.md`。

参数原样来自 `$ARGUMENTS`。可选 `--path <dir>`。未给 `--path` 时用当前工作目录。对话里说明通道和来源：手动输入给出新增、更正或确认；本地文件给出文件路径；飞书给出链接；代码给出仓库地址和系统名。不提交，不推送。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

编排：

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。飞书通道加 `--need-lark`。失败则停止。
2. 确认目标路径为知识仓库根（存在 `KB.yaml`）。
3. 登记 or 定位来源。检索旧条目执行 `python3 <plugin-root>/scripts/search.py --kb-root <dir> --query <text>`。新编号执行 `python3 <plugin-root>/scripts/next_id.py --kb-root <dir> --type <TYPE> --domain <CODE>`。
4. 手动输入：按 `workflows/ingest.md` 的共同步骤写入。
5. 本地文件：设置 `KB_SOURCE_PATH` 后执行 `python3 <plugin-root>/scripts/source_read.py --kb-root <dir> --source <来源编号> --json`，从 `text_path` 读正文再写入。
6. 飞书：执行 `python3 <plugin-root>/scripts/source_read.py --kb-root <dir> --source <来源编号> --json`，从 `text_path` 读正文，`diff_path` 存在时只看差异涉及的章节，再写入。
7. 代码：执行 `python3 <plugin-root>/scripts/source_read.py --kb-root <dir> --source <来源编号> --json`。`changed` 为 `null` 时派发 `agents/` 下的五个扫描子代理做首轮；为 `true` 时只重跑 `diff_path` 涉及的维度；为 `false` 时只更新 `最近验证`。合并产出后做交叉核对，再写入。
8. 执行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`，失败项清零。
9. 展示差异。写入主维护者的工作副本，不写本机镜像。不提交、不推送。
