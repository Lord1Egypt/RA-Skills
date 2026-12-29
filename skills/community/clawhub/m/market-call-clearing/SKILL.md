---
name: market-call-clearing
display_name: "双边集合竞价清算与成交分配"
version: "1.0.0"
description: "Compute a uniform clearing price and allocate whole lots by price and sequence."
description_zh: "对单一标的限价订单逐价试算，按价格和序号分配成交手数，提示无交叉。"
---
# 双边集合竞价清算与成交分配

适用于单轮集合竞价复算、分配核对和无交叉排查。仅供辅助测算，不构成最终审计结论或实际成交凭证。
规则与阈值均为拟议 / PENDING_POLICY_PARAM，无额外可配置阈值。输入应使用同一价格单位和手数口径。
不核验订单真实性、时钟或市场规则，不处理撤单、费用、资金交割或逐对撮合。

## 使用示例

在仓库根目录执行，`--demo` 与 `--input` 必须二选一，`--format` 可选 `json` 或默认的 `md`，`--strict-exit` 可省略。用 `-h` 或 `--help` 查看帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input orders.json --format json --strict-exit
```

演示先计算下例，再计算最高买价 9、最低卖价 11 的无交叉订单簿。三个命令依次返回 2、0、0。
第三条命令使用以下 UTF-8 文件 `orders.json`（可带 BOM）。

```json
{
  "orders": [
    {"order_id":"B1","side":"buy","limit_price":"10.50","lots":2,"sequence":3},
    {"order_id":"B2","side":"buy","limit_price":10,"lots":4,"sequence":1},
    {"order_id":"S1","side":"sell","limit_price":10,"lots":5,"sequence":2}
  ]
}
```

报价 10 可买 6 手、可卖 5 手，报价 10.5 仅可买 2 手。清算价为 10，成交 5 手。
B1 先成交 2 手，B2 成交 3 手、剩余 1 手，S1 成交 5 手，均按 10 结算。

## 输入约定

顶层对象仅含非空数组 `orders`，元素为订单对象。禁止重复键、多余字段及显式 null。

|字段|约束|
|---|---|
|side|必填字符串，严格为 buy 或 sell|
|limit_price|必填，非负十进制限价，允许零|
|lots|必填，正整数手数|
|sequence|必填，非负整数，全簿唯一，越小越早，允许乱序输入|
|order_id|可选，全簿唯一、区分大小写的非空字符串，仅 ASCII 字母、数字、下划线和短横线|

数值可用普通十进制 JSON 数字或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串。整数允许全零小数部分，负零归零（手数仍须大于零）。
数字和数字字符串均拒绝科学计数法（`e` 或 `E`）及非有限数。拒绝布尔值及字符串内的空白或控制字符，包括 C0、DEL 和 C1，即使以 JSON 转义形式输入也会拒绝。

使用 Decimal 和 ROUND_HALF_UP，限价只作比较，不截位。手数汇总及分配在局部上下文中进行。
设最大单笔手数的整数位数为 d，订单总条数的十进制位数为 k，精度取 `max(34, d + k)`，调整指数上限 `Emax` 至少为精度减一，以容纳进位。实际规模受 Decimal 实现和可用内存限制。

## 规则与边界

|条件|结果|
|---|---|
|限价低于 / 等于 / 高于候选价|买单分别排除 / 计入 / 计入，卖单分别计入 / 计入 / 排除|
|候选档位|取全部不同报价，成交量为可买和可卖手数的较小值|
|选择清算价|优先选择成交量最大的档位，最大成交量为零时无清算价|
|成交量并列|优先绝对手数差较小者，再取较低报价|
|示例中 B1 改为限价 10，手数为 999999 或 1000000 个连续的 9|同价买量加 4 后增加一位，清算价 10，成交 5 手，B2 先成交 4 手，B1 成交 1 手，严格模式退出 0|
|最高买价低于最低卖价或缺一侧|CRITICAL，NO_CROSS，无清算价，所有成交为零|
|最高买价等于或高于最低卖价|双方各分配清算量，买价从高到低、卖价从低到高，同价按序号升序|
|合格订单手数小于 / 等于 / 大于本侧剩余额度|全成并继续 / 全成并用尽 / 仅成交剩余额度|
|重复序号或标识、手数小于等于零等非法输入|标准错误输出提示，退出 1，无报告|

有效输入默认退出 0。启用严格模式后，任一簿有 CRITICAL 则退出 2，仍输出报告，无严重告警则退出 0。

## JSON 输出

所有业务数值均为普通十进制字符串，去除小数尾零。无值用 null。

- 顶层 `policy` 为拟议标记，`disclaimer` 为辅助工具声明，`reports` 为报告数组，文件输入一项，演示两项。
- 每项含 `clearing_price`（无交叉为 null）、`matched_lots`（单侧成交量）、`candidates`、`allocations`、`alerts`。
- `candidates` 按 `price` 升序，每项另含 `buy_lots`、`sell_lots`、`matched_lots`、`imbalance`（绝对差）。
- `allocations` 先买后卖，各侧按优先级列出全部订单。每项含 `order_id`（未提供为 null）、`side`、`sequence`、`limit_price`、`lots`、`filled_lots`、`remaining_lots`、`fill_price`（未成交为 null）。
- `alerts` 正常为空数组，无交叉时含一项，字段为 `level`、`code`、`message`（中文提示）。

## 资源索引

- `engine.py` 清算引擎、命令行与报告
- `test_engine.py` 标准库单元测试、文档示例和命令行验证
- `SKILL.md` 输入输出与边界说明
