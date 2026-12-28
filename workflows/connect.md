# 连接默认知识库

1. 解析插件根并运行 preflight。
2. 校验知识仓库地址：不得含用户名密码，不得是本机绝对路径，不得是 `file://`。
3. 本机根目录为 `$KB_HOME`，未设则为 `~/.kb/`。写入 `config.json`：

```json
{
  "schema": 1,
  "default_repository": "<url>",
  "updated_at": "<UTC，Z 结尾>"
}
```

只有本入口写 `default_repository`。
4. 运行 `python3 <plugin-root>/scripts/sync_mirror.py --repository <url> --json`。失败则保留已写入的配置，并报告原因。
5. 回报默认库地址与当前 `trunk_commit`（同步结果中的 `pinned_commit`）。
