# 审核流程

谁用：主维护者，在知识仓库工作副本中。使用者的问答反馈以提案分支的形式进入待审列表，审核后采纳的合入主干。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

审核决定只能由主维护者给出。Agent 负责列出、检查、记录和落地，不代答。

## 1. 列出待审提案

```text
python3 <plugin-root>/scripts/preflight.py
python3 <plugin-root>/scripts/review.py list --work <工作副本> --json
```

`list` 会先拉取远端的提案分支。`pending` 是待审列表，每项含提案编号、来源、类型、提交人、涉及的条目草稿。`decided` 是主干上已有审核记录的提案，不用再处理。列表为空时告知主维护者后结束。

## 2. 自动检查

对每个待审提案：

```text
python3 <plugin-root>/scripts/review.py check --work <工作副本> --proposal <提案编号> --json
```

检查五项：分支是否只改了 `proposals/` 下的文件；提案字段与条目草稿能否通过草稿检查；是否与已有条目重复；是否与已有条目的视角矛盾；是否含敏感信息。把 `findings` 逐条给主维护者看。

`ok` 为 `false` 的提案不能采纳，只能退回或驳回。`out_of_scope` 非空时说明分支改了提案以外的文件。

## 3. 主维护者决定

逐条请主维护者给出决定，取值为：采纳、修改后采纳、退回、驳回。

- 采纳：条目草稿原样落地。
- 修改后采纳：主维护者说明改什么，Agent 改完提案文件后再落地，修改说明写进提案记录。
- 退回：需要提交人补充。在 `--note` 里写明要补充什么。
- 驳回：不采纳，在 `--note` 里写明原因。

采纳时同时确定落地条目的置信度。有其它来源佐证，或提交人就是该领域的负责人，记 `confirmed`；否则记 `inferred`。主维护者不指定时沿用草稿里的置信度。

## 4. 落地

每个有决定的提案：

1. 确认工作副本干净且在主干上，然后新建分支 `review/<提案编号>`。
2. 执行：

```text
python3 <plugin-root>/scripts/review.py apply --work <工作副本> --proposal <提案编号> --decision <决定> [--confidence <confirmed|inferred>] --note <说明> --yes --json
```

   采纳和修改后采纳时，脚本把条目草稿落到 `knowledge/`，分配正式编号，登记问答反馈来源，更新索引、变更记录，并在 `proposals/` 下写入带决定的提案记录。退回和驳回只写提案记录和变更记录。脚本只改文件，不提交，不推送。
3. 执行 `python3 <plugin-root>/scripts/lint.py --kb-root <工作副本>`。失败项清零。
4. 把 `entries` 和改动文件给主维护者看，确认后提交到 `review/<提案编号>` 分支。
5. 用推送选项发起合并请求：

```text
git push --set-upstream origin review/<提案编号> -o merge_request.create -o merge_request.target=<主干分支> -o merge_request.title="审核 <提案编号>"
```

6. 告知主维护者到 GitLab 界面完成合并。合并后提交人在合并请求里收到结果。

退回或驳回的提案，在合并请求里写明原因后由主维护者在界面关闭，再执行下面的命令删除远端提案分支：

```text
python3 <plugin-root>/scripts/proposal.py withdraw --repository <知识仓库地址> --id <提案编号> --yes --json
```

## 5. 回报

列出每个提案的决定、落地的条目编号、是否已发起合并请求，以及需要主维护者在界面完成的事项。
