# connect

谁用：使用者。项目已有 `.kb.yaml` 时不必执行。

## 参数

知识仓库地址。缺失时询问后停止。

## 编排

1. 执行命令：`python3 "$KB_PLUGIN_ROOT/scripts/preflight.py"`。失败则停止并给出修复办法。
2. 校验地址：不得含用户名密码，不得是本机绝对路径，不得是 `file://`。不通过则说明原因并停止，不写配置。
3. 写入本机配置。根目录是 `$KB_HOME`，未设置则为 `~/.kb/`。只更新 `config.json` 的 `default_repository`，`schema` 为 1，`updated_at` 用 UTC、以 `Z` 结尾。不要把该文件写进任何仓库。
4. 执行命令：`python3 "$KB_PLUGIN_ROOT/scripts/sync_mirror.py" --repository <url> --json`。若会话启动上下文里有 `kb_session_id`，追加 `--session <session_id>`。
5. 同步失败时保留已写入的配置，并报告原因。不改用别的库。

完成时回报默认库地址与当前主干提交号。同步结果里的 `pinned_commit` 即该提交号。
