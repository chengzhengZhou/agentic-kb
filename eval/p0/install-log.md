# P0 安装与建库记录

日期：2026-12-28

本次只做不依赖 Claude 的建库、录入、lint 和克隆核对。这不是 14 题验收。安装步骤没有执行。

安装 未执行
建库 PASS
录入 PASS
录入后 lint PASS

下面的命令记录不改变上面四行判定。

## 命令与结果

建库：

```text
python3 scripts/init_kb.py --path <tmp>/sample-kb --domain-name 青石巷社区食堂 --domain-code CANTEEN --system 预约前台 --system 厨房出餐台 --system 账本服务 --json
```

退出 0。骨架生成，并执行了 `git init -b main`。

空库 lint：

```text
python3 scripts/lint.py --kb-root <tmp>/sample-kb --today 2026-12-28
```

输出 `FAIL 0 WARN 0`，退出 0。

录入：按 `eval/p0/sample-entries.md` 写入恰好 20 条，覆盖八类，其中 `RULE-CANTEEN-004` 的视角为规划。写入位置是上述 `init` 得到的临时知识仓库。

录入后 lint：

```text
python3 scripts/lint.py --kb-root <tmp>/sample-kb --today 2026-12-28
```

输出 `FAIL 0 WARN 0`，退出 0。预置 `eval/p0/sample-kb` 与这次录入结果逐文件一致，其 lint 同样是 `FAIL 0 WARN 0`。对照 lint 不代替本步。

克隆核对：验收的人把该临时知识仓库提交到主干 `main`，提交号 `9897b3220806cd090e467497fec3cdaaaf75a035`。然后做成 `<tmp>/git/sample-kb.git`，执行：

```text
git daemon --reuseaddr --export-all --base-path=<tmp>/git --port=19418
git clone git://127.0.0.1:19418/sample-kb.git <tmp>/cloned
```

克隆退出 0。克隆出的主干能读到 20 条，编号不重复。对克隆库再跑 lint，输出 `FAIL 0 WARN 0`，退出 0。随后已关掉 `git daemon`。没有改仓库里的 `eval/p0/sample-project/.kb.yaml`。

安装：第 8.3 节命令未执行。本任务要求不调用 Claude，也不改全局 Claude Code 配置。
