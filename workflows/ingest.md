# 手动录入流程

P0 只接受手动输入。飞书、代码、文件、问答反馈通道说明未做并停止。

写入位置是主维护者的知识仓库工作副本，不是 `$KB_HOME/mirrors/`。

1. 解析插件根并运行 preflight。
2. 目标路径未给时用当前工作目录。确认该目录含 `KB.yaml`。
3. 登记来源。P0 手动录入的来源类型为 `用户确认`。来源编号匹配 `^[a-z][a-z0-9-]{1,62}$`。写入 `sources/source-index.md`，字段为类型、名称、获取位置、访问要求、可用性。获取位置可写 `对话确认`。不写本机路径，不写带凭据的链接。
4. 用 `python3 <plugin-root>/scripts/search.py --kb-root <dir> --query <text>` 找相关旧条目，判断新增、强化、修正、冲突、疑似过期、过期、被替代或规划落地。
5. 按方案 7.2 定风险。低风险直接写工作副本。中高风险先问再写。
6. 新条目用 `python3 <plugin-root>/scripts/next_id.py --kb-root <dir> --type <TYPE> --domain <CODE>` 分配编号。
7. 更新条目文件、`knowledge/index.md`、`sources/source-index.md`、`changelog.md`。变更记录写上插件版本（读 `version-policy.json` 的 `plugin_version`）。条目格式见知识仓库 `AGENTS.md` 与详设第 1.7 节：三级标题、全角冒号字段、`结论：` 段。
8. 运行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`，失败项清零。
9. 展示差异。不提交、不推送。
