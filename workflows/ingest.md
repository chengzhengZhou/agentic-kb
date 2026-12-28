# ingest

谁用：主维护者，在知识仓库工作副本中。P0 只做手动录入。

## 参数

可选 `--path <dir>`。未给时用当前工作目录。

## 通道

只接受手动输入：新增一条知识、更正已有条目、确认待定条目。
飞书、代码、文件、问答反馈：说明 P0 未做，然后退出。

## 编排

1. 执行命令：`python3 "$KB_PLUGIN_ROOT/scripts/preflight.py"`。失败则停止并给出修复办法。
2. 确认目标路径是知识仓库根：该目录有 `KB.yaml`。否则停止。
3. 登记 `用户确认` 来源。来源编号匹配 `^[a-z][a-z0-9-]{1,62}$`。`sources/source-index.md` 用二级标题写来源编号，并写类型、名称、获取位置、访问要求、可用性。获取位置写 `对话确认`。不写本机路径，不写带凭据的链接。
4. 执行命令查找相关旧条目：
   `python3 "$KB_PLUGIN_ROOT/scripts/search.py" --kb-root <工作副本> --query <text>`
   由执行者判断是不是同一件事。同一件事只保留一条。
5. 按风险决定是否先确认：
   - 低风险：新增且主题不在高风险清单、强化、含义不变的措辞或定位修正、规划落地。直接写工作副本。
   - 中风险：结论改变且不在高风险清单、冲突、疑似过期、过期。先问用户再写。
   - 高风险：系统职责或边界、数据归属、核心流程、状态流转、涉及资金的规则；以及这些主题上改写已有 active 条目的结论；领域负责人的确认与在用代码不一致。先问用户再写。
   - 一次入库取最高风险。只要有一条是高风险，这一轮里所有中高风险的变化都先确认。
   - 未决冲突标 `disputed` 并写冲突记录。未决的疑似过期标 `candidate-deprecated`。
6. 新条目执行：
   `python3 "$KB_PLUGIN_ROOT/scripts/next_id.py" --kb-root <工作副本> --type <TYPE> --domain <CODE>`
   用返回的完整编号。
7. 在主维护者的工作副本里更新条目、`knowledge/index.md`、`sources/source-index.md`、`changelog.md`。不要写入本机镜像目录。
   - 条目字段与枚举按知识仓库约定书写。`TERM` 以外不写别名。
   - 索引表头保持 `文件`、`定位`、`加载时机`。`knowledge/` 下每个 Markdown 文件都有一行。
   - `changelog.md` 追加一节，写上 `version-policy.json` 里的 `plugin_version`。
8. 执行 `python3 "$KB_PLUGIN_ROOT/scripts/lint.py" --kb-root <工作副本>`。失败项清零。有失败项则修正后重跑，或丢弃本次工作副本改动。
9. 展示 diff。不提交，不推送。

手动确认的置信度：主维护者或领域负责人的确认可记 `confirmed`。普通使用者的单次确认记 `inferred`，并说明不能单独作为依据。没有证据的猜测不登记。
