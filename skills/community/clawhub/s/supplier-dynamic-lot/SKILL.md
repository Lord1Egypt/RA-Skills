---
name: supplier-dynamic-lot
display_name: "动态批量采购跨期最优订货"
version: "1.0.0"
description: "Minimize finite-horizon ordering, purchase and holding costs and verify inventory."
description_zh: "对单品逐期需求求最优订货批量，复核库存并检查拟议预算。"
---
# 动态批量采购跨期最优订货

适用于已知需求、固定订货费、分期单价和库存持有费的单品采购。
仅作采购测算辅助工具，不构成最终审计意见或下单授权。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 input.json，或用 --input - 从标准输入读取。

~~~sh
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
~~~

~~~json
{
  "period_ids": ["P1", "P2", "P3"],
  "demand": [4, 3, 5],
  "setup_fees": [8, 8, 8],
  "unit_costs": [10, 10, 9],
  "holding_rates": ["0.5", "0.5", "0.5"],
  "budget": "140"
}
~~~

示例订货量依次为 7、0、5，期末库存为 3、0、0。固定费 16.00 元，
货款 115.00 元，持有费 1.50 元，总成本 132.50 元，无预警。
内置演示采用另一组数据，总成本 1325.00 元，超过拟议预算 1300 元。

--demo 与 --input 路径必须且只能选一个。--format 可选 json 或 md（默认）。
-h 或 --help 显示帮助。有效输入默认退出 0。加 --strict-exit 后仅 CRITICAL
退出 2，仍输出报告。参数或输入错误退出 1，错误写入标准错误流。

## JSON 输入

UTF-8 对象，允许 BOM，拒绝重复键、未知键及缺少必填键。按数组下标从早到晚对齐，
四个必填数组等长，支持 1 至 1000 期。以下数值均为非负普通十进制 JSON 数或字符串，
整数部分 1 至 30 位，小数部分如有为 1 至 12 位，允许负零并归零。
拒绝布尔值、空白、指数写法、非有限数和控制字符。

|字段|要求|含义|
|---|---|---|
|demand|必填数值数组|各期需求量，可分割|
|setup_fees|必填数值数组|每次正量订货的固定费，元|
|unit_costs|必填数值数组|当期采购单价，元/单位|
|holding_rates|必填数值数组|每单位期末库存带入下一期的费用，元/单位/期，末期库存为零|
|period_ids|可选等长字符串数组|唯一标签，区分大小写，1 至 40 个 ASCII 字母、数字、汉字（一至鿿）、下划线或短横线，默认 P1、P2 等，不解析为日期|
|budget|可选数值|总预算，元，拟议 / PENDING_POLICY_PARAM，省略则不检查|

## 算法与边界

初始库存为零，期初到货，期内满足需求，末期结清。无容量上限、缺货、提前期、
折扣或残值。预算仅用于对最优解告警。其他条件需另行复核。

对连续区间 i 至 j，在 i 订购区间需求总量 Q。区间成本为正量固定费加
Q 乘 i 期单价，再加每个期末剩余需求乘对应持有费率的合计。
F(0)=0，F(j) 取所有 F(i−1) 加区间成本的最小值。同成本优先更早的最后区间起点，
递归回溯前缀。倒序增量计费，时间 O(n²)，空间 O(n)。
逐期用上期库存加订货减需求复核，同时独立核对总成本。复核失败退出 1。

|精确条件|结果|严格退出码|
|---|---|---|
|需求小于零或数组不等长|输入无效|1|
|区间需求等于零|免固定费，不生成正量订单|按预算|
|区间需求大于零|计一次固定费|按预算|
|总成本小于预算或未设预算|无预警|0|
|总成本等于预算|WARNING / AT_BUDGET|0|
|总成本大于预算|CRITICAL / OVER_BUDGET|2|

## JSON 输出

- title、policy、disclaimer 为标题、预算标记（拟议 / PENDING_POLICY_PARAM）和辅助工具声明字符串。
- budget 为精确十进制字符串或 null。alerts 为数组，元素含 level、code、message 三个字符串。
- order_count 为正量订单整数个数，stock_verified 为复核通过的布尔值 true。
- setup_cost、purchase_cost、holding_cost、total_cost 为固定费、货款、持有费及总成本。
  exact_total 为未舍入总成本字符串。
- periods 按期排列。每项含 period_id 标签，demand、order_qty、end_stock 分别为
  需求、订货量、期末库存的精确十进制字符串，整数不带小数尾零。
  setup_cost、purchase_cost、holding_cost 为该期费用，prefix_min_cost 为截至该期
  单独求解并结清的最优成本，可能与完整计划的累计支出不同。

成本展示字段均为元，独立以 ROUND_HALF_UP 保留两位的字符串，分项显示之和可能有尾差。
优化和预算比较均使用舍入前的 Decimal 值。

## 资源索引

- engine.py 提供命令行、求解器与报告。
- test_engine.py 提供单元测试、枚举对照和命令行验证。
