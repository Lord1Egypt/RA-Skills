---
name: trade-shipment-tolerance
display_name: "跟单结算数量金额容差核验"
version: "1.0.0"
description: "Check whole-unit final shipment bounds under fixed pricing, independent tolerances and a credit cap."
description_zh: "按固定单价核验累计数量、金额和信用额度，推导尾批可装整件范围。"
---
# 跟单结算数量金额容差核验

用于固定单价、同一币种的分批装运复核。容差与信用额度均为 **拟议 / PENDING_POLICY_PARAM**。
仅作辅助核验，不构成最终审计或付款依据。未核实单据、合同条款或额度有效性，不处理汇率、费用、变价、分批舍入或撤销。

## 使用示例

在仓库根目录运行，示例输入另存为 `input.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
正常及仅 WARNING 返回 0。有 CRITICAL 时仅加 `--strict-exit` 返回 2，否则返回 0。
参数、文件、数据错误或基础交集为空返回 1，错误写入 stderr。

```json
{
  "contract_units": 1000,
  "unit_price": "12.50",
  "qty_minus_pct": 5,
  "qty_plus_pct": 8,
  "value_minus_pct": 3,
  "value_plus_pct": 6,
  "credit_cap": 12800,
  "lots": [{"id":"A","units":600},{"id":"B","units":424}]
}
```

示例累计可行 970 至 1024 件，尾批可装 370 至 424 件。计划正好用满 12800.00，仅 CAP_LIMIT，退出 0。
内置演示把尾批改为 425 件，增加 EXCESS，严格模式退出 2。

## 输入约定

UTF-8 JSON 对象，允许 BOM。示例字段全部必填，禁止多余字段、重复键。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位 ASCII 数字，可带小数点及 1 至 12 位小数。
不接受正号、空白、指数、非有限值或布尔值。负零归零。

|字段|含义与范围|
|---|---|
|contract_units|合同件数，正整数|
|unit_price / credit_cap|固定单价、累计信用额度，均为正数|
|qty_minus_pct / qty_plus_pct|数量下浮、上浮百分数，各为 0 至 100，5 表示 5%|
|value_minus_pct / value_plus_pct|金额下浮、上浮百分数，同上，独立输入|
|lots|1 至 10000 个对象，按支用先后排列，最后一个为计划尾批，其余均已支用|
|lots[].id|唯一字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|lots[].units|该批正整数件数，接受整数值小数|

数组位置是唯一顺序依据，无时间戳，调用方需确认顺序。批号仅作标识。

## 规则与边界

数量基数为合同件数 Q，金额基数为 Q × 单价 P。分别以下浮率 d 和上浮率 u 得到闭区间
[B × (100 − d) / 100, B × (100 + u) / 100]。金额上限取原上限与额度的较小者。
金额下限除以 P 向上取整，上限除以 P 向下取整，与数量区间及正整数取交集得到 [L,H]。
前批合计 E，尾批区间为 [max(1,L−E),H−E]。不对前批逐批应用累计下限。

|条件|结果|
|---|---|
|额度低于金额下限或累计无可行正整件|输入无效|
|额度小于原金额上限|WARNING CAP_LIMIT，等于或大于不提示|
|E ≥ H|CRITICAL NO_ROOM，尾批区间为 null|
|累计件数小于 L / 大于 H|CRITICAL SHORT / EXCESS，可与其他提示并存|
|累计件数等于 L、等于 H 或在两者之间|无严重冲突|

## JSON 输出

所有数值均为字符串。区间为两元素数组，依次为下限和上限。件数不补零。
金额展示用 ROUND_HALF_UP 保留两位，核验使用未舍入值，单价与额度保留输入有效精度。

|字段|内容|
|---|---|
|title / policy / disclaimer|标题、拟议标记、辅助工具声明|
|contract_units / unit_price / credit_cap|合同件数、单价、额度|
|tolerances|对象，键与输入四个百分数字段相同|
|contract_value / quantity_band|合同金额、未取整数量区间|
|value_band / capped_band|原金额区间、额度约束后金额区间|
|value_units / feasible_units|额度约束后金额折算整件区间、累计可行整件区间|
|earlier_units / earlier_value|前批累计件数和金额|
|final_id / final_band / final_units|尾批批号、可行整件区间或 null、计划件数|
|total_units / total_value|含计划的累计件数与金额|
|alerts|对象数组，无提示为空。每项含字符串 level、code、message，级别和代码见边界表|

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI。
- `test_engine.py` 覆盖计算、输入校验、文档示例及进程退出码。
