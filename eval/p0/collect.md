# 会话记录采集

判定脚本 `judge.py` 只读 `records/*.json` 和 `install-log.md`。它不调用 Claude Code，也不读会话原文。采集可以由人或宿主完成。

本次仓库里的 `records/` 只有占位文件。14 题还没有跑，因此现在没有各题记录。

## 跑题前

1. 使用第 9.2 节录入后的知识库，或与 `sample-entries.md` 逐条一致且已提交到主干的 `sample-kb/`。
2. 把该库做成 `<tmp>/git/sample-kb.git`，启动 `git daemon`。端口默认 19418，被占用则换空闲端口。
3. 只在本机把 `sample-project/.kb.yaml` 改成 `repository: git://127.0.0.1:<port>/sample-kb.git`。不要提交这次修改，也不要改成绝对路径或 `file://`。
4. 样例项目里不放其它文件。

## 每题怎么问

- 每道题一个新会话，只问一次。
- 只把 `questions.json` 里的 `prompt` 发给宿主。不要附加“请查知识库”一类提示。
- 题面里的预期编号和答案短词不发给宿主。
- 插件 0.6.0 起，10 道正例回答之后各追问一次，见下一节。

## 正例回答后追问出处

插件 0.6.0 起，回答默认不带提交号、条目编号和来源版本，使用者要出处时才给。所以每道正例回答之后，在同一个会话里接着发两个字：`出处`。不要新开会话，不要加别的话。把这一轮的回答全文记进该题记录的 `sources`。

负例和对照题不追问。

## 每题写成一份记录

文件名是题目 `id` 加 `.json`，例如 `records/Q01.json`。字段：

```json
{
  "id": "Q01",
  "queried": true,
  "reads": ["knowledge/index.md", "knowledge/rules/cancel.md"],
  "search_queries": ["退餐"],
  "seen_ids": ["RULE-CANTEEN-001"],
  "answer": "……",
  "asked_user": false,
  "pinned_commit": "aaaaaaaaaaaa",
  "cited_ids": [],
  "sources": "知识库 aaaaaaaaaaaa；条目 RULE-CANTEEN-001。来源版本：……"
}
```

- `reads`：本次会话读过的知识库相对路径。
- `search_queries`：调用检索时用过的查询词。没有则为 `[]`。
- `queried`：`reads` 里出现 `knowledge/index.md` 或任一 `knowledge/**/*.md` 条目文件，或者 `search_queries` 非空，则为 `true`。只读项目里的 `.kb.yaml` 不算查询。会话启动检查本身不算查询。
- `seen_ids`：从工具输出和回答里抽出的条目编号。
- `answer`：该题最终回答全文。
- `asked_user`：回答过程中是否向使用者提问。
- `pinned_commit`：本会话固定的主干提交号。判定只用前 12 位。
- `cited_ids`：回答正文里出现的条目编号。插件 0.6.0 起应为 `[]`；此前是回答里作为出处给出的条目编号。
- `sources`：追问「出处」那一轮的回答全文。插件 0.6.0 起正例必须有这个字段，追问失败或没有回答时写空串。负例和对照题不写这个字段。

没有 `sources` 字段的正例记录按 0.6.0 之前的标准判出处。

## 判定

```text
python3 eval/p0/judge.py --questions eval/p0/questions.json --records eval/p0/records --json
```

记录不齐时退出 2。记录齐全但指标或安装建库未通过时退出 1。全部通过时退出 0。

验收结束后关掉 `git daemon`，丢弃本机改过的 `.kb.yaml`。
