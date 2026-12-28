# 连接默认知识库

谁用：使用者。项目已有 `.kb.yaml` 时不必执行。

插件根：已设置 `KB_PLUGIN_ROOT` 时用该目录；未设置时用含 `version-policy.json` 的目录。下文 `<plugin-root>` 即该目录。

详设第 3.1 节的脚本清单没有 connect 专用脚本。第 7.4 节的编排是：运行前检查、校验地址、写入 `config.json`、再调用 `sync_mirror.py`。本流程按这一节执行，不另设 connect 脚本。

## 参数

知识仓库地址。缺失时询问后停止。

## 编排

1. 执行 `python3 <plugin-root>/scripts/preflight.py`。失败则停止并给出修复办法。
2. 校验知识仓库地址：不得含用户名密码，不得是本机绝对路径，不得是 `file://`。不通过则说明原因并停止，不写配置。
3. 本机根目录为 `$KB_HOME`，未设则为 `~/.kb/`。写入 `config.json`：

```json
{
  "schema": 1,
  "default_repository": "<url>",
  "updated_at": "<UTC，Z 结尾>"
}
```

只更新 `default_repository`。只有本入口写该字段。不要把该文件写进任何仓库。
4. 执行：

```text
python3 <plugin-root>/scripts/sync_mirror.py --repository <url> --json
```

若会话启动上下文里有 `kb_session_id`，追加 `--session <session_id>`。
5. 同步失败时保留已写入的配置，并报告原因。不改用别的库。

完成时回报默认库地址与当前主干提交号。同步结果里的 `pinned_commit` 即该提交号。
