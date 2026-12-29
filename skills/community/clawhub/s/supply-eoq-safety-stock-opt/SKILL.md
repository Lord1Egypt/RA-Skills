---
name: supply-eoq-safety-stock-opt
display_name: "供应链经济订货批量（EOQ）、动态安全库存、再订货点与 ABC-XYZ 库存分级优化器"
version: "1.0.0"
description: "Compare all-unit price breaks, size replenishment buffers and classify inventory by value and demand variability."
description_zh: "离线核算多 SKU 补货批量与成本，提示缺货、呆库存及超储占资。"
---
# 供应链经济订货批量（EOQ）、动态安全库存、再订货点与 ABC-XYZ 库存分级优化器

适用于采购比价、补货复核和库存盘点。仅作库存决策辅助工具，不构成最终审计意见或采购指令。
所有服务水平、分级阈值与预警规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

Python 3.10+，在本目录执行。将下方 JSON 存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
有效输入默认退出 0。加 `--strict-exit` 后有 CRITICAL 返回 2，只有 WARNING 或无预警返回 0。
参数、文件或输入无效返回 1，错误写入标准错误。演示含缺货、正常、超储和呆库存。

```json
{
  "year_days": 100,
  "policy": {"a_pct": 80, "b_pct": 95, "x_cv": "0.5", "y_cv": 1},
  "skus": [{
    "id": "ITEM-A", "annual_demand": 100, "order_cost": 2, "holding_cost": 1,
    "daily_std": 0, "lead_days": 5, "lead_std": 0, "service_pct": 95,
    "current_on_hand": 3, "on_order": 2,
    "prices": [{"min_qty": 0, "unit_price": 10}, {"min_qty": 25, "unit_price": 9}]
  }]
}
```

示例 EOQ 为 20，折扣档批量 25 的年总成本为 920.50 元。库存位置与再订货点均为 5，分级 CX，退出 0。

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝重复键、未知字段和空列表。除注明可选外均必填。
数值用 JSON 数或普通十进制字符串，非负，最大 10^12，整数部分最多 13 位、小数最多 6 位。
允许负零。数值字符串须匹配 `-?[0-9]{1,13}(?:\.[0-9]{1,6})?`，并满足对应字段的范围。
拒绝布尔值、非有限值及指数形式（JSON 数和字符串均禁用）。字段名和字符串值均不允许 C0、DEL 或 C1 控制字符，即使使用 JSON 转义也会拒绝。各 SKU 使用一致的金额单位（元）及各自一致的数量单位。

|层级|字段|含义及边界|
|---|---|---|
|根|skus|1 至 1000 个 SKU 对象|
|根|year_days|可选，年计入天数，整数 1 至 366，默认 365|
|根|policy|可选对象，各字段可独立省略|
|policy|a_pct, b_pct|累计百分数，默认 80、95，0 < a_pct < b_pct < 100|
|policy|x_cv, y_cv|变异系数分界，默认 0.5、1，0 ≤ x_cv < y_cv|
|SKU|id|唯一、区分大小写，1 至 48 位 ASCII 字母数字、下划线或连字符，首位字母或数字|
|SKU|annual_demand, order_cost, holding_cost|年需求 D、单次订货费 S、每单位年持有费 H，S 和 H 必须为正|
|SKU|daily_std, lead_days, lead_std|日需求标准差 σd、平均交期 L（天）、交期标准差 σL（天）。相应均值为零时标准差必须为零|
|SKU|service_pct|单侧周期服务水平百分数，支持 90 至 99 的整数及 97.5、99.5、99.9，无插值|
|SKU|current_on_hand, on_order|现货、在途|
|SKU|prices|1 至 100 个整批报价对象，按起订量升序提供|
|报价|min_qty, unit_price|首档起点为 0，此后严格递增。单价为正且严格递减。左闭右开，末档无上限|

## 计算与边界

- 日均 d = D / year_days。按独立波动与正态近似，安全库存 SS = Z × √(L × σd² + d² × σL²)，ROP = d × L + SS。Z 为内置 18 位小数分位值。
- EOQ = √(2DS/H)。各档候选 Q 取 EOQ 与起点较大值。达到下一档起点时跳过本档，下一档起点的订货与持有成本之和不增且单价更低。
- 年成本 = D × 单价 + (D × S) / Q + (Q/2 + SS) × H。年订货次数 D/Q 只用于展示。EOQ 处订货费与周期库存持有费均为 √(DSH/2)。D 为零仅保留首档，批量、次数与成本均为零。
- 选择年成本最低的候选，精确同成本选较小 Q。比较时消去各档共同的 SS × H。两个折扣起点按分子分母交叉相乘，与 EOQ 比较时先扣除 EOQ 档采购费，再将正差与 √(2DSH) 平方比较。比较不使用展示值。
- 基准年耗用额 = D × 首档单价，按金额降序、同额按 id 升序。累计含当前项，单一正需求 SKU 因占 100% 归 C。
- 异常现货数量 = max(0, 现货 − Q − SS)，其中 Q 为选中批量。占资按首档单价计算。以 H × year_days 为公分母，EOQ 档用 √(2DSH) 表示 Q × H，先将异常现货的分子乘首档单价再除以公分母。例如 SS 为 0、现货为 1.75、Q 为 5/3 时，异常现货为 1/12，首档价 10.02 元对应占资 0.835 元，展示为 0.84 元。
- 使用 128 位 Decimal 和 Decimal.sqrt()。年总成本先通分合计，再做除法。展示用 ROUND_HALF_UP，费用、年耗用额与占资固定两位小数。单价 `unit_price` 按输入数值回显，去掉小数末尾的零，最多保留 6 位小数。其他计算量最多 24 位小数。分项与合计独立舍入，显示合计可能有尾差。

|条件|结果|
|---|---|
|累计百分数 ≤ a_pct、介于两界且 ≤ b_pct、> b_pct|依次 A、B、C|
|CV = σd / d ≤ x_cv、介于两界且 ≤ y_cv、> y_cv|依次 X、Y、Z，与 ABC 组合成九格|
|现货 + 在途 < ROP|CRITICAL STOCKOUT，等于或高于不触发|
|D > 0 且现货 > Q + SS|WARNING OVERSTOCK，超出部分计占资，等于不触发|
|D = 0|归 CZ，现货 > 0 时 WARNING DEAD_STOCK，全部现货计占资|

连续批量、固定 H、整批同价，未计包装取整、库容、资金上限、欠交与在途到货时点。呆库存仅按零需求识别，需另核实库龄。

## JSON 输出

所有数值均为定点字符串，未定义值为 null。JSON 保留原始 id。Markdown 展示相同决策和候选成本，标题与预警中的 id 将每个下划线转义为 `\_`，使 GFM 渲染后仍可区分 `A-B` 和 `A-__B__`。

- 根字段 `title, disclaimer, policy_status, year_days, policy, total_annual_value, skus, alerts`。policy 回显四个有效阈值，total_annual_value 为基准年耗用总额。
- skus 按分级顺序输出。每项含 `id, annual_value, cumulative_pct, cv, abc, xyz, box`，分别为标识、基准年耗用额、累计百分数、变异系数、两维等级及组合。总额为零时累计百分数为 null，零需求时 cv 为 null。
- 每项另含 `daily_mean, service_pct, z, safety_stock, rop, position, eoq, excess_qty, tied_capital`，分别为日均需求、服务水平、分位值、安全库存、再订货点、库存位置、理论批量、异常现货数量及其按首档价计的占资。
- 每项的 `candidates` 为按批量递增的候选数组，`best` 为选中的候选对象。候选字段 `min_qty, unit_price, quantity, orders_per_year, cycle_stock, purchase, ordering, holding, total` 依次为档位起点、单价（最多 6 位小数）、批量、年订货次数、周期库存、年采购费、年订货费、年持有费及年总成本。
- alerts 为数组，元素含 `id, level, code`，等级和代码见边界表。无预警时为空数组。

## 资源索引

- `engine.py` 提供离线计算、演示和双格式报告。
- `test_engine.py` 覆盖边界、异常输入、本文示例与 CLI 退出码。
