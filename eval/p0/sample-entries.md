# 样例条目

下面恰好 20 条，全部虚构，业务域是青石巷社区食堂，领域 code 为 CANTEEN。
P0 手动录入时，先按方案把这些条目写入 `init` 得到的知识仓库，再更新索引、来源索引和变更记录。
来源类型用 `用户确认`，获取位置写 `对话确认`。不要写本机路径。

## 来源

# 来源索引

## note-canteen-code

- 类型：用户确认
- 名称：虚构食堂系统职责确认
- 获取位置：对话确认
- 访问要求：公开
- 可用性：available

## note-canteen-handbook

- 类型：用户确认
- 名称：虚构食堂手册确认
- 获取位置：对话确认
- 访问要求：公开
- 可用性：available

## note-canteen-meeting

- 类型：用户确认
- 名称：虚构食堂运营会确认
- 获取位置：对话确认
- 访问要求：公开
- 可用性：available

## note-canteen-ops

- 类型：用户确认
- 名称：虚构食堂运营说明确认
- 获取位置：对话确认
- 访问要求：公开
- 可用性：available

## 索引应登记的文件

# 索引

| 文件 | 定位 | 加载时机 |
|---|---|---|
| overview.md | 范围与最重要约束 | 必读 |
| index.md | 本索引 | 必读 |
| terms.md | 术语 | 涉及餐卡、窗口预约或爽约时 |
| domains/booking.md | 就餐预约的对象与范围 | 涉及就餐预约或预约单时 |
| domains/meal-card.md | 餐卡账户的对象与范围 | 涉及餐卡账户或余额时 |
| rules/cancel.md | 退餐时限 | 涉及退餐或取消预约时 |
| rules/quota.md | 同一餐次预约份数 | 涉及一张餐卡能订几份时 |
| rules/no-show.md | 逾期未取如何记爽约 | 涉及订了不取时 |
| flows/pickup.md | 从预约到取餐的步骤 | 涉及订完怎么取餐时 |
| flows/refund.md | 退餐与退回余额的步骤 | 涉及退餐后余额怎么回去时 |
| systems/booking-desk.md | 预约前台的职责与边界 | 涉及预约前台管什么时 |
| systems/kitchen-board.md | 厨房出餐台的职责与边界 | 涉及叫号或取餐核销时 |
| systems/ledger.md | 账本服务的职责与边界 | 涉及谁记账时 |
| data/booking-order.md | 预约单的归属与读写方 | 涉及预约单由谁写入时 |
| data/card-balance.md | 餐卡余额的归属与读写方 | 涉及谁能改余额时 |
| decisions/no-show-penalty.md | 连续爽约后的停权决定 | 涉及多次爽约时 |
| decisions/no-withdraw.md | 余额能否提现的决定 | 涉及餐卡余额能否取出时 |
| constraints/pickup-mismatch.md | 取餐方式的说法不一致 | 涉及扫码还是叫号时 |
| constraints/ledger-only.md | 禁止绕过账本改余额 | 涉及直接改余额时 |

## 变更记录

# 变更记录

## 2026-12-28 手动录入

- 插件版本：0.1.0
- 新增：CONSTRAINT-CANTEEN-001、CONSTRAINT-CANTEEN-002、DATA-CANTEEN-001、DATA-CANTEEN-002、DECISION-CANTEEN-001、DECISION-CANTEEN-002、DOM-CANTEEN-001、DOM-CANTEEN-002、FLOW-CANTEEN-001、FLOW-CANTEEN-002、RULE-CANTEEN-001、RULE-CANTEEN-002、RULE-CANTEEN-003、RULE-CANTEEN-004、SYS-CANTEEN-001、SYS-CANTEEN-002、SYS-CANTEEN-003、TERM-CANTEEN-001、TERM-CANTEEN-002、TERM-CANTEEN-003
- 强化：无
- 修正：无
- 状态变化：无

## 条目正文

写入 `knowledge/constraints/ledger-only.md`：

# 余额写入约束

### CONSTRAINT-CANTEEN-002 余额变更必须走账本服务

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-ops](../../sources/source-index.md#note-canteen-ops) §4.2
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：任何后台都不得直接改餐卡余额。充值、扣款、退餐回补必须调用账本服务。绕过账本改余额会造成余额和流水对不上。

写入 `knowledge/constraints/pickup-mismatch.md`：

# 取餐方式不一致

### CONSTRAINT-CANTEEN-001 手册写扫码取餐，线上仍是窗口叫号

- 状态：disputed
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../../sources/source-index.md#note-canteen-handbook) §5.1
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 冲突记录：手册 §5.1 写住户到窗后扫码取餐；出餐台现行做法仍按窗口叫号核销。虚构的领域负责人确认线上目前按叫号执行。

结论：回答取餐方式时，不能只引用手册里的扫码说法。线上现状是窗口叫号。手册与实现尚未改到一致。

写入 `knowledge/data/booking-order.md`：

# 预约单

### DATA-CANTEEN-001 预约单

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-code](../../sources/source-index.md#note-canteen-code) 预约单记录
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：预约单由预约前台创建，记录餐卡、餐次、窗口和状态。厨房出餐台只能把状态写成已取餐或爽约，不能新建预约单，也不能改餐次。

写入 `knowledge/data/card-balance.md`：

# 餐卡余额

### DATA-CANTEEN-002 餐卡余额

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-code](../../sources/source-index.md#note-canteen-code) 余额记录
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：餐卡余额归账本服务所有。预约前台和厨房出餐台只读余额，不能直接改余额。余额与账本流水必须一致。

写入 `knowledge/decisions/no-show-penalty.md`：

# 爽约停权

### DECISION-CANTEEN-001 连续爽约三次暂停预约七天

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-meeting](../../sources/source-index.md#note-canteen-meeting) 决议 1
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：同一张餐卡连续爽约三次后，暂停该卡预约七天。停权由预约前台执行。七天后自动恢复。

写入 `knowledge/decisions/no-withdraw.md`：

# 余额提现

### DECISION-CANTEEN-002 餐卡余额不支持提现

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-meeting](../../sources/source-index.md#note-canteen-meeting) 决议 2
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：餐卡余额只能用于本食堂预约扣款，不能提现，也不能转到其他住户的餐卡。退餐只把该笔餐费退回原卡余额。

写入 `knowledge/domains/booking.md`：

# 就餐预约

### DOM-CANTEEN-001 就餐预约

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../../sources/source-index.md#note-canteen-handbook) §2
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 相关系统：预约前台、厨房出餐台、账本服务

结论：就餐预约覆盖住户选定餐次、生成预约单、到点取餐和开餐前退餐。核心对象是预约单。它不包含菜谱定价、座位安排和对外配送。

写入 `knowledge/domains/meal-card.md`：

# 餐卡账户

### DOM-CANTEEN-002 餐卡账户

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../../sources/source-index.md#note-canteen-handbook) §3
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 相关系统：账本服务、预约前台

结论：餐卡账户记录住户的预付余额和爽约次数。充值、扣餐费、退餐回补都记在这个账户上。账户不提供提现，也不记录取餐叫号。

写入 `knowledge/flows/pickup.md`：

# 取餐流程

### FLOW-CANTEEN-001 预约到取餐

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-ops](../../sources/source-index.md#note-canteen-ops) §3.1
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 相关系统：预约前台、厨房出餐台、账本服务

结论：住户先在预约前台用有效餐卡提交窗口预约，前台生成预约单并请账本服务扣减餐费。开餐后住户到对应窗口，由厨房出餐台按叫号核销预约单。核销成功才算取餐完成。

写入 `knowledge/flows/refund.md`：

# 退餐流程

### FLOW-CANTEEN-002 退餐与退回余额

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-ops](../../sources/source-index.md#note-canteen-ops) §3.3
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 相关系统：预约前台、账本服务

结论：住户在时限内向预约前台提交退餐。前台把预约单标为已退，再请账本服务把该餐费退回餐卡余额。厨房出餐台不参与退餐。

写入 `knowledge/rules/cancel.md`：

# 退餐时限

### RULE-CANTEEN-001 退餐须在开餐前 2 小时提交

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../../sources/source-index.md#note-canteen-handbook) §4.1
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：住户退掉已预约的餐次，必须在该餐次开餐前 2 小时提交。晚于此时限的退餐申请一律拒绝，预约单保持有效。

### RULE-CANTEEN-004 退餐窗口拟改为开餐前 4 小时

- 状态：active
- 置信度：confirmed
- 视角：规划
- 来源：[note-canteen-meeting](../../sources/source-index.md#note-canteen-meeting) 决议 3
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：运营会决定把退餐时限改成开餐前 4 小时，但尚未上线。现状仍以开餐前 2 小时为准。

写入 `knowledge/rules/no-show.md`：

# 爽约认定

### RULE-CANTEEN-003 开餐后 30 分钟未取餐记一次爽约

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-ops](../../sources/source-index.md#note-canteen-ops) §2.4
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：预约单在开餐后 30 分钟仍未核销，记一次爽约。已按时退餐的预约单不记爽约。

写入 `knowledge/rules/quota.md`：

# 预约份数

### RULE-CANTEEN-002 一张餐卡同一餐次只能预约一份

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../../sources/source-index.md#note-canteen-handbook) §4.2
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：同一张餐卡在同一个午餐或晚餐餐次里只能预约一份。再订第二份会被拒绝。不同餐次互不影响。

写入 `knowledge/systems/booking-desk.md`：

# 预约前台

### SYS-CANTEEN-001 预约前台

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-code](../../sources/source-index.md#note-canteen-code) 预约前台职责
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：预约前台负责受理窗口预约和退餐申请，生成或关闭预约单，并向账本服务发起扣款或回补。它不负责窗口叫号，不负责核销取餐，也不直接改餐卡余额。

## 约定

对外只提供预约、退餐和查询本人预约单。叫号和核销留给厨房出餐台。

写入 `knowledge/systems/kitchen-board.md`：

# 厨房出餐台

### SYS-CANTEEN-002 厨房出餐台

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-code](../../sources/source-index.md#note-canteen-code) 出餐台职责
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：厨房出餐台负责按窗口叫号、核销预约单，并在开餐后 30 分钟扫描未取餐记录。它不接受新的预约，不办理退餐，也不改餐卡余额。

## 约定

核销只认有效且未退的预约单。已退预约单叫到号也不出餐。

写入 `knowledge/systems/ledger.md`：

# 账本服务

### SYS-CANTEEN-003 账本服务

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-code](../../sources/source-index.md#note-canteen-code) 账本职责
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无

结论：账本服务是餐卡余额的唯一记账方，负责充值入账、预约扣款和退餐回补。它不生成预约单，不叫号，也不办理提现。

## 约定

任何余额变动都留下一笔账本流水。预约前台和出餐台只能请求记账，不能改余额数字。

写入 `knowledge/terms.md`：

# 术语

### TERM-CANTEEN-001 餐卡

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../sources/source-index.md#note-canteen-handbook) §1.1
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 别名：饭卡，食堂卡

结论：餐卡是青石巷社区食堂发给住户的预付账户凭证，用来预约餐次和支付餐费。它不是取餐号，也不等于窗口预约本身。

### TERM-CANTEEN-002 窗口预约

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-handbook](../sources/source-index.md#note-canteen-handbook) §1.2
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 别名：订餐，报餐

结论：窗口预约是住户在开餐前选定某一餐次和窗口、生成一张预约单的动作。预约成功只表示占到一份餐，不表示已经取餐。

### TERM-CANTEEN-003 爽约

- 状态：active
- 置信度：confirmed
- 视角：现状
- 来源：[note-canteen-ops](../sources/source-index.md#note-canteen-ops) §2.4
- 来源版本：确认 2026-12-28（2026-12-28 读取）
- 首次记录：2026-12-28
- 最近验证：2026-12-28
- 替代：无
- 别名：未取餐，放鸽子

结论：爽约指预约单在取餐截止后仍未核销。爽约记录挂在餐卡上，供停权决定使用。

总览可改成与预置对照库 `eval/p0/sample-kb/knowledge/overview.md` 相同的虚构范围说明。
