---
name: kb-query
description: 当任务涉及业务术语、业务规则、业务流程、系统职责或边界、数据归属，或需要假设系统现有行为时使用。通用知识题、纯技术题、与业务现状无关的编程问题不要使用。使用者不必输入命令。
---

# kb-query

按下面顺序执行。脚本路径在运行时解析：已设置 `KB_PLUGIN_ROOT` 时用该目录，否则使用含 `version-policy.json` 的插件根。不要写死安装目录。下文 `<plugin-root>` 即解析后的目录。只调用该目录下的真实脚本 `preflight.py`、`sync_mirror.py`、`search.py`。

1. 执行命令：`python3 <plugin-root>/scripts/preflight.py`。失败则停止，把脚本给出的原因和修复办法告诉使用者。
2. 从会话启动上下文里读取 `kb_session_id` 行，得到会话键。没有该行则停止，回答拿不到会话键。不要改用工作目录、进程号或仓库键。然后执行：
   `python3 <plugin-root>/scripts/sync_mirror.py --resolve --cwd <项目根> --session <session_id> --json`
   得到 `pinned_commit` 与 `mirror_path`。未连接则停止，回答说明未连接。项目登记的库失败时说明原因并询问，不改用默认库。
3. 执行命令，只通过下面的接口读取已固定提交上的文件：
   `python3 <plugin-root>/scripts/sync_mirror.py --cat AGENTS.md --session <session_id>`
   `python3 <plugin-root>/scripts/sync_mirror.py --cat knowledge/overview.md --session <session_id>`
   `python3 <plugin-root>/scripts/sync_mirror.py --cat knowledge/index.md --session <session_id>`
4. 按索引「加载时机」打开命中文件，仍用 `--cat`。需要按编号、标题、别名定位时执行：
   `python3 <plugin-root>/scripts/search.py --kb-root <mirror_path> --commit <pinned_commit> --query <text>`
5. 只根据读到的条目回答。不打开镜像工作区里未固定的文件，不凭路径猜测未索引文件。不直接执行 `git show`。
6. 回答前逐条满足下面的规范。

使用者明确要求刷新知识库时，先执行 `python3 <plugin-root>/scripts/sync_mirror.py --refresh --session <session_id>`，再用新的固定提交继续读。刷新失败则保持原固定提交，按离线处理。

知识库 `format_version` 大于插件支持的上限时，停止查询并提示升级插件。

## 回答规范

回答写给提问的人看。条目编号、提交号、来源版本是维护者核对用的定位信息，默认不写进回答，使用者要出处时才给。

- 正文：先给结论，再写知识库没写的部分和要向使用者确认的问题。正文里不写条目编号、提交号和来源版本。知识库 `AGENTS.md` 讲的是怎么写条目、怎么改库，回答的写法只按本规范。
- 结论跟着条目走：每条业务结论都要能对上读到的一条条目。条目里的适用范围、对象和限定词照原样保留，不扩大，不把几个相近叫法合成一个。知识库没写的，照实说没写，不用推断补上。
- 来源标记：回答里有来自知识库的业务结论时，末尾单独一行写 `（业务结论来自知识库，需要出处时告诉我）`。查没查知识库，靠这一行和「没查库」那一行看出来。
- 出处：使用者要出处（如「出处」「依据了哪些条目」「来源版本」）时，末尾不写来源标记，改写 `知识库 <pinned_commit 前 12 位>；条目 <编号列表>`，并给出所用条目的来源版本。出处只列在末尾，正文仍不夹编号。
- 不能单独作依据：置信度不是 `confirmed`，或状态不是 `active`，或视角是 `规划`：在对应的那条结论旁边用平常的话说明，如「这一条是推断，未经确认」「这一条是规划，尚未上线」，并优先向使用者提问。不把 `inferred` 这类字段取值写进回答。
- 版本：同一会话不换提交号，除非使用者要求刷新。
- 离线：同步结果 `offline=true`，或 `sync_status` 为 `offline` 时，末尾写 `最近同步时间：<last_sync_at 或 从未成功同步>`，并说明可能不是最新。
- 查不到：写明知识库没有该内容，并向使用者提问。使用者回答后按技能 kb-feedback 记录候选；回答不了时记一条“登记知识缺口”。
- 没查库：问题涉及业务知识但未走本技能：明确写「这次没有查阅知识库」。
- 负例对照：通用题、纯技术题不调用本技能。

使用者纠正了基于知识库的说法，或对话中做出了业务或架构决策时，同样按技能 kb-feedback 记录候选。更正、确认类候选的 `related_ids` 填这次读到的相关条目编号，与回答里写没写编号无关。
