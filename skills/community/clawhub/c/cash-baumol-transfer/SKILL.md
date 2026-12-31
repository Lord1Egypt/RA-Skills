---
name: cash-baumol-transfer
display_name: "资金归集最优划拨批量"
version: "1.0.0"
description: "Compare adjacent Baumol transfer lots and measure savings against daily transfers."
description_zh: "按期间资金需求、固定手续费、期间收益率和批量单位测算最优整批划拨金额。"
---
# 资金归集最优划拨批量

适用于资金归集、补款批量选择和每日划拨成本复核。仅作资金测算辅助工具，不构成最终审计结论或划拨指令。

## 使用示例

从仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

以下单情景为 input.json 的完整内容。

```json
{"D":300000,"F":"10","r":0.01,"L":5000,"days":30}
```

连续批量为 24494.90 元。候选 20000、25000 元分别成本 250.00、245.00 元。
选择 25000 元，每日基准成本 350.00 元，节省 105.00 元，退出 0。
演示另含批量单位 100000 元的情景，增支 180.00 元，严格模式退出 2。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
有效输入默认退出 0。加 `--strict-exit` 时任一 CRITICAL 返回 2，仅 WARNING 或无预警返回 0。
文件、参数或数据错误写入标准错误并退出 1。使用 `-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8（可带 BOM）。单个情景对象，或仅含 scenarios 的对象，值为非空情景数组。
拒绝重复键、未知字段。批量输入任一情景无效时整批拒绝。

|字段|含义及约束|
|---|---|
|D|期间现金需求，元|
|F|每次划拨固定费用，元|
|r|同一期间的收益率，直接用小数，如 0.01 表示 1%|
|L|最小划拨单位，元|
|days|期间天数，正整数，允许 30.00|
|id|单情景可省略，默认 single。数组内必填且区分大小写、不得重复。限 1 至 64 位 ASCII 字母、数字、下划线、短横线|

五个数值均必填且严格为正，接受 JSON 数值或普通十进制字符串，整数部分 1 至 36 位，可附 1 至 18 位小数。
不接受指数、布尔值、非有限数、空白、百分号或正号。位数限制用于计算精度管理。

## 规则与边界

连续批量 x = √(2DF/r)，期间成本 C(q) = DF/q + rq/2。
每日等额基准不受 L 限制，批量为 D/days，成本为 days × F + rD/(2 × days)。
节省额为每日成本减所选成本。决策均使用舍入前的值。

|条件|处理|
|---|---|
|x < L|仅评估 L|
|x 为 L 的正整数倍|仅评估 x|
|其余情况|评估夹住 x 的相邻倍数 a < b|
|2DF <、=、> rab|分别选 a、a、b，平局向下|
|节省额 < 0|CRITICAL / NEGATIVE_SAVINGS|
|节省额 ≥ 0|无增支预警|
|所选批量 > D|WARNING / OVER_PERIOD_NEED，等于或低于 D 不触发|

预警条件均为**拟议 / PENDING_POLICY_PARAM**，两项可同时触发。
假设资金匀速消耗、费用和收益率固定。模型允许跨期持有，未限制批量上限，未模拟尾批、到账延迟或实际交易次数取整。

## JSON 输出

- 根对象含字符串 title、policy、disclaimer 和按输入顺序排列的 results 数组。
- 每项含字符串 id、对象 inputs（D、F、r、L、days）、连续批量 continuous_lot、
  候选数组 candidates（按批量升序，每项含 lot、cost）、所选批量 optimal_lot、
  成本 optimal_cost、每日批量 daily_lot、每日方案期间成本 daily_cost、节省额 savings、预警数组 alerts。
- alerts 每项含字符串 level、code、message，无预警为空数组。
- 所有数值输出为十进制字符串。inputs、lot、optimal_lot 保留精确值并去除多余末尾零。
  其余金额独立按 ROUND_HALF_UP 保留两位，显示差额可能与展示成本相减相差一分。微小增支显示 0.00 时仍可触发预警。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示、计算和中文报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
