# connect

把一个知识仓库记为默认库。参数：知识仓库地址。项目已有 `.kb.yaml` 时不必执行。

编排：

1. 解析插件根，执行 preflight。
2. 校验地址：无凭据、非本机绝对路径、非 `file://`。
3. 写入 `$KB_HOME/config.json`（未设 `KB_HOME` 则为 `~/.kb/config.json`）的 `default_repository`。只有 connect 写该字段。时间用 UTC、`Z` 结尾。
4. 执行 `python3 <plugin-root>/scripts/sync_mirror.py --repository <url> --json`。失败则保留配置并报告原因。
5. 回报默认库地址与当前主干提交号。

流程正文见 `workflows/connect.md`。
