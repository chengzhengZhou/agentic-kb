# P2 验收步骤与记录

对应方案第 14 节的 P2 验收和 `docs/design/p2.md` 第 7 节。内容全部虚构。P2 不含合入。

## 材料

| 路径 | 内容 |
|---|---|
| `sample-repo/` | 虚构的样例申请服务，Python，含接口、规则、状态、数据访问、事件和测试 |
| `sample-repo-v2/` | 同仓库的增量版本：申请时限从 7 天改为 5 天，增加确认接口 |
| `expected-scan.json` | 首轮扫描应产出的条目 |
| `expected-incremental.json` | 增量应产生的变化 |
| `expected-cross.json` | 文档与代码交叉核对应得到的状态 |
| `proposal-fixture.json` | 一条问答反馈草稿和审核后的预期 |
| `judge.py` | 判定脚本，不依赖宿主 |

## 步骤

### 零、准备

1. 生成样例代码仓库，记下输出的 `first_commit` 和 `second_commit`：

   ```text
   python3 eval/p2/judge.py setup --dest <空目录>
   ```

2. 用 `init` 建库，领域 `SAMPLE`，提交到主干。
3. 按 `eval/p1/acceptance.md` 第一步，用回放数据 `--fixture-dir eval/p1/sources` 对 `doc-sample-rules` 做一次入库，得到三条视角为 `规划` 的规则。提交。

### 一、首轮扫描

1. 在来源索引登记代码来源：类型 `代码仓库`，编号 `code-sample-svc`，获取位置填一个 `git.example.com` 形式的占位地址。
2. 读取，锁定到第一版提交：

   ```text
   python3 scripts/source_read.py --kb-root <知识仓库> --source code-sample-svc --repo <样例仓库> --commit <first_commit> --json
   ```

   真实来源不加 `--repo` 和 `--commit`，由脚本克隆到 `$KB_HOME/checkouts/`。
3. 按 `workflows/ingest.md` 的「代码」一节派发五个子代理，合并产出后写入。把 `版本`、`最近读取` 写回来源索引。提交。
4. 交叉核对：对 `doc-sample-rules` 的三条规则逐条对照代码。申请时限和退订时限都已在代码里实现，视角改为 `现状` 并补上代码来源。提交。
5. 把此刻的知识仓库复制一份，作为第二部分的 `--before`。
6. 判定：

   ```text
   python3 eval/p2/judge.py scan --kb-root <知识仓库>
   ```

   通过条件：预期条目全部产出，每条代码来源的条目 `来源版本` 以 `commit` 开头，系统文件含「## 约定」小节，lint 失败项为零。

### 二、增量

1. 读取第二版提交：

   ```text
   python3 scripts/source_read.py --kb-root <知识仓库> --source code-sample-svc --repo <样例仓库> --commit <second_commit> --json
   ```

2. `diff_path` 列出两个变更文件。只重跑规则维度和对外能力维度：申请时限改为 5 天，旧条目归为「修正」；新增的确认接口补进对外能力。其余代码来源的条目只更新 `最近验证`，提交号统一更新为第二版。提交。
3. 交叉核对：文档说 7 天，代码已是 5 天，把该条目标为 `disputed`，在 `冲突记录` 里并列两种说法和各自出处。提交。
4. 判定：

   ```text
   python3 eval/p2/judge.py incremental --before <第一部分复制的一份> --after <知识仓库>
   python3 eval/p2/judge.py cross --kb-root <知识仓库>
   ```

   通过条件：修正后的条目来源版本为第二版提交号；未受影响条目结论不变、`最近验证` 已更新；新增的对外能力已登记；交叉核对的三种处理各至少出现一次。

### 三、审核合入

1. 按 `eval/p1/acceptance.md` 第三步准备一个可推送的知识仓库。草稿用 `proposal-fixture.json`，按 `workflows/feedback.md` 生成并推送提案分支。
2. 在主维护者的工作副本里按 `workflows/review.md` 执行：`review.py list` 能看到该提案，`review.py check` 通过，主维护者决定采纳，置信度定为 `confirmed`，执行 `review.py apply`，lint 失败项为零。
3. 判定：

   ```text
   python3 eval/p2/judge.py review --kb-root <工作副本> --proposal <提案编号>
   ```

   通过条件：提案记录的审核决定为采纳，对应条目已落到 `knowledge/` 且来源指向该提案，来源索引登记了该提案，lint 失败项为零。

### 四、一次判定

```text
python3 eval/p2/judge.py all --kb-root <第一部分复制的一份> --after <当前知识仓库>
```

### 真实来源

用 7.3 指定的真实代码仓库和 GitLab 上的真实知识仓库各跑一遍，回放材料照旧全部虚构。真实仓库的提交号不是 `first_commit` 和 `second_commit`，在提交历史里选两个，前后各一个。P1 遗留的问答反馈复验并入本节，通过条件即审核合入一项。

## 记录

| 项 | 值 |
|---|---|
| 日期 | 待填 |
| 来源方式 | 待填 |
| 宿主与模型 | 待填 |
| 插件版本 | `0.3.0` |
| 首轮扫描 | 待填 |
| 增量 | 待填 |
| 交叉核对 | 待填 |
| 审核合入 | 待填 |
| 结论 | 待填 |
