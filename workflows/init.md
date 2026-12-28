# 建库流程

谁用：主维护者。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。不要把安装路径写进知识仓库。下文 `<plugin-root>` 即该目录。只调用该目录下的真实脚本。

## 参数

- `--path <dir>` 必填
- `--domain-name <name>` 必填
- `--domain-code <code>` 必填
- `--system <name>` 可重复

缺必填参数时说明用法并停止。

## 编排

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败时把 stdout 中的 reason 与 fix 告诉使用者并停止。
2. 执行：

```text
python3 <plugin-root>/scripts/init_kb.py --path <dir> --domain-name <name> --domain-code <code> [--system <name>]...
```

每个 `--system` 原样追加。需要结构化结果时加 `--json`。目标已有 `KB.yaml` 时退出 1。脚本复制 `templates/kb/`，写入领域，目录还不是 Git 仓库时执行 `git init -b main`。不添加 remote，不提交，不推送。
3. 执行 `python3 <plugin-root>/scripts/lint.py --kb-root <dir>`。失败项须为 0。空库允许尚无条目文件。
4. 提示主维护者检查生成结果后自行提交并添加 remote。不提交，不推送。

完成时，目标目录具备知识仓库骨架。
