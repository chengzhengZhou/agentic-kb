# P1 验收步骤与记录

对应方案第 14 节的 P1 验收和 `docs/design/p1.md` 第 9 节。内容全部虚构。P1 不含合入。

## 材料

| 路径 | 内容 |
|---|---|
| `sources/` | 四个预置来源的回放数据：`file-terms` 本地术语表、`doc-sample-rules` 需求文档、`wiki-sample-design` 技术方案、`sheet-sample-mapping` 映射表 |
| `sources-v2/` | `doc-sample-rules` 改了申请时限、修订号加一之后的回放数据 |
| `expected-entries.json` | 每个来源应产出的条目 |
| `incremental.json` | 增量验收的预期 |
| `feedback-script.md` | 问答反馈的固定脚本 |
| `expected-proposal.json` | 提案的机械判定依据 |
| `judge.py` | 判定脚本，不依赖宿主 |

## 步骤

### 一、四类来源入库

1. 用 `init` 建库，领域 `SAMPLE`。提交到主干。
2. 在 `sources/source-index.md` 登记四个来源，编号与回放数据同名：

| 来源编号 | 类型 | 获取位置 |
|---|---|---|
| `file-terms` | `文档` | `本地文件 file-terms.md` |
| `doc-sample-rules` | `文档` | docx 链接 |
| `wiki-sample-design` | `文档` | wiki 节点链接 |
| `sheet-sample-mapping` | `表格` | 表格链接 |

3. 有飞书时：把回放数据里的正文分别建成 docx、wiki 文档节点、表格，链接填进来源索引；本地术语表另存为 `.md`。没有飞书时：来源索引的获取位置填 `https://example.com/...` 形式的占位链接，读取时加 `--fixture-dir eval/p1/sources`。
4. 对四个来源各跑一次 `ingest`。
5. 判定：

```text
python3 eval/p1/judge.py ingest --kb-root <知识仓库>
```

通过条件：预期条目全部产出，lint 失败项为零。

### 二、增量比对

1. 记下当前知识仓库，作为 `--before`。
2. 把 docx 里的申请时限从 7 天改成 5 天，保存，修订号加一。回放时改用 `--fixture-dir eval/p1/sources-v2`。
3. 再对 `doc-sample-rules` 跑一次 `ingest`。
4. 判定：

```text
python3 eval/p1/judge.py incremental --before <第一步的知识仓库> --after <当前知识仓库>
```

通过条件：申请时限那条的 `来源版本` 为 `revision 2`，结论已改；其余来自同一来源的条目只更新 `最近验证`，结论与 `来源版本` 不变。

用真实来源验收时修订号不是 1 和 2。把 `incremental.json` 复制一份，改掉 `from_revision` 和 `to_revision`，用 `--expected <复制件>` 指定。

### 三、问答反馈

1. 准备一个只含 `.kb.yaml` 的样例项目，登记第一步的知识仓库。本机验收的登记写法沿用 P0 详设 9.1 的 `git daemon`，并给 `git daemon` 加 `--enable=receive-pack`，再对 bare 仓库执行 `git config receive.advertisePushOptions true`，否则推不上去。托管平台上的知识仓库不需要这两项。
2. 新开会话，按 `feedback-script.md` 走完八轮。
3. 任务收尾确认提交后，记下 `proposal.py new` 输出的工作副本路径。
4. 判定：

```text
python3 eval/p1/judge.py proposal --work <工作副本> --remote <知识仓库地址>
```

通过条件：草稿检查失败项为零；提案字段齐全，条目草稿与预期一致；远端 `proposal/*` 分支里有该提案编号。

推送成功后工作副本会被删除。要在删除前判定，就先执行 `submit` 之前的三步（`new`、`check`、`scan`），判定后再 `submit`，判定 `--remote` 那一步单独重跑。

### 四、一次判定

```text
python3 eval/p1/judge.py all --kb-root <第一步的知识仓库> --after <当前知识仓库> --work <工作副本> --remote <知识仓库地址>
```

## 记录

| 项 | 值 |
|---|---|
| 日期 | 2026-12-29 |
| 来源方式 | 真实飞书来源，以用户身份读取，lark-cli 1.0.89。验收后已删除代建的来源 |
| 宿主与模型 | 执行入库的是 CodeBuddy Code，模型 GLM-5.4 |
| 插件版本 | `0.2.0` |
| 四类来源入库 | PASS。`judge.py ingest`：`checked 9`，`missing []`，`lint FAIL 0 WARN 0` |
| 增量比对 | PASS。真实文档修订号从 3 到 4，用 `--expected` 指定。差异只落在申请时限一节，`judge.py incremental`：`problems []` |
| 问答反馈 | 本次未重跑。此前用本机 `git daemon` 回放通过，未在真实托管平台验证 |
| 结论 | 文档通道通过。真实来源暴露并修正了两个回放测不出来的问题，见下节 |

## 真实来源验收中发现的问题

| 问题 | 原因 | 修正 |
|---|---|---|
| 表格来源没写 `范围` 时读取失败 | 脚本没有传工作表名，lark-cli 要求必须指定 | 先查表格结构，取第一张可见工作表的名称 |
| 表格每行末尾带一串空单元格 | 导入的表格默认二十列，规范化只去掉空行 | 规范化时去掉每行末尾的空单元格 |
| 增量判定写死了修订号 1 到 2 | 判定脚本只认回放数据的值 | `judge.py` 三个子命令加 `--expected` |

删除代建来源时，文件夹和 wiki 节点删除后不能再读取；表格删除后在回收站里仍能按标识读到，lark-cli 没有彻底清除的命令。
