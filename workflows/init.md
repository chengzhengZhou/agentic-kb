# init

谁用：主维护者。

插件根：环境变量 `KB_PLUGIN_ROOT`；未设置时使用含 `version-policy.json` 的目录。

## 参数

- `--path <dir>` 必填
- `--domain-name <name>` 必填
- `--domain-code <code>` 必填
- `--system <name>` 可重复

缺必填参数时说明用法并停止。

## 编排

1. 执行命令：`python3 "$KB_PLUGIN_ROOT/scripts/preflight.py"`。失败则给出原因和修复办法并停止。
2. 执行命令：
   `python3 "$KB_PLUGIN_ROOT/scripts/init_kb.py" --path <dir> --domain-name <name> --domain-code <code>`
   每个 `--system` 原样追加。需要结构化结果时加 `--json`。
3. 对目标目录执行 `python3 "$KB_PLUGIN_ROOT/scripts/lint.py" --kb-root <dir>`。失败项须为 0。空库允许尚无条目文件。
4. 提示主维护者自行检查后提交并添加 remote。不提交，不推送。

完成时，目标目录具备知识仓库骨架。
