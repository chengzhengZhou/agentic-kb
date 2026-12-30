# 知识模型摘要

条目八类：术语 `TERM`、领域 `DOM`、业务规则 `RULE`、流程 `FLOW`、系统 `SYS`、数据 `DATA`、决策 `DECISION`、约束与风险 `CONSTRAINT`。

编号：`<类型>-<领域code>-<三位序号>`。

状态：`active` `inferred` `disputed` `candidate-deprecated` `deprecated` `superseded` `unknown`。

置信度：`confirmed` `inferred` `low`。

视角：`现状` `规划`。

字段行使用全角冒号。结论段以 `结论：` 开头。类名、方法名、版本号不进结论。

来源类型：`用户确认` `文档` `代码仓库` `表格` `妙记` `问答反馈`。代码来源的版本是 `commit <提交号>`，定位写到路径和符号；问答反馈的来源是提案编号对应的登记项。

`knowledge/systems/` 下每个文件的末尾有「## 约定」小节，写该系统的工程约定。

查询读本机镜像已固定的主干提交。检索入口只有 `scripts/search.py`。
