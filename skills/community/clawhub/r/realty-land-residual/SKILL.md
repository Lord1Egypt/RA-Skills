---
name: realty-land-residual
display_name: "开发地块剩余地价反推"
version: "1.0.0"
description: "Estimate residual land value from sales, fees, construction costs and target profit on cost."
description_zh: "按分项销售额、销售费用、建造成本、成本利润率和土地费率反推地价总额，提示负值。"
---
# 开发地块剩余地价反推

适用于开发方案初筛与成本复核。仅作辅助测算，须人工复核，不构成正式估价或最终审计结论。
测算参数和负值预警口径均为**拟议 / PENDING_POLICY_PARAM**。仅按输入静态反推，不另估税费、融资成本或时间价值。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下列脱敏数据保存为 UTF-8 文件 `case.json`。

```json
{
  "items": [
    {"id": "A", "area": "100", "price": 6000},
    {"id": "B", "area": 50, "price": "3000"}
  ],
  "sales_fees": 30000,
  "build_costs": "390000",
  "profit_rate": "0.20",
  "land_fee_rate": 0.05
}
```

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件的销售总额为 750000.00 元，净销售额为 720000.00 元，成本上限为 600000.00 元，
含费土地预算为 210000.00 元，剩余地价为 200000.00 元，预警为空。内置演示另用负值场景。

`--input <path.json>` 与 `--demo` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 仅在出现 CRITICAL 时将成功返回码从 0 改为 2。文件、输入或参数错误返回 1，错误写入 stderr。
`-h` 或 `--help` 显示帮助。

## 输入结构

顶层为对象，以下字段全部必填，拒绝多余字段、重复键和重复编号。

|字段|类型与口径|
|---|---|
|items|1 至 10000 个对象组成的数组，每项仅含下列三个字段|
|items[].id|区分大小写的唯一字符串，1 至 64 个英文字母、数字、下划线或短横线|
|items[].area|正数，可售面积，平方米|
|items[].price|非负数，单价，元/平方米|
|sales_fees|非负数，项目销售费用总额，元|
|build_costs|非负数，项目建造成本总额，元，不含土地与销售费用|
|profit_rate|非负数，目标成本利润率|
|land_fee_rate|非负数，以剩余地价为基数的土地附加费率|

数值可用 JSON 数字或十进制字符串，整数部分 1 至 24 位，小数部分如有则为 1 至 12 位。
仅接受 ASCII 数字，可带前置负号，负零归零。拒绝空白、布尔值、指数、非有限值和百分号。
费率按倍数填写，0.2 表示 20%，1 表示 100%，允许超过 1。请人工核对计量单位和费用是否重复。

## 输出与规则

JSON 顶层包含以下字段。除数组及其成员对象外，各值均为字符串。Markdown 展示相同测算口径。

|字段|含义或算法|
|---|---|
|title、policy、disclaimer|标题、拟议标记、辅助使用声明|
|items|按原顺序返回 id、area、price 和 sales（面积 × 单价）|
|sales_fees、build_costs、profit_rate、land_fee_rate|规范化的原始参数|
|gross_sales、net_sales|分项销售额之和、销售总额减销售费用|
|cost_limit|净销售额 ÷（1 + 成本利润率）|
|land_budget|成本上限减建造成本|
|residual_land_price|含费土地预算 ÷（1 + 土地费率），单位为元|
|alerts|空数组或一个含 level、code、message（中文提示）的对象组成的数组|

原始数值去除小数末尾零。Decimal 精度 160，计算金额仅输出时用 ROUND_HALF_UP 保留两位，
舍入为零时显示 0.00。明细显示值之和可能与汇总显示值有分差。

|未舍入剩余地价|level / code|严格模式返回码|
|---|---|---|
|小于零|CRITICAL / NEGATIVE_RESIDUAL|2|
|等于零|无预警|0|
|大于零|无预警|0|

## 资源索引

- `engine.py` 提供 CLI、输入校验、反推和报告。
- `test_engine.py` 覆盖边界、输入异常、文档示例及进程返回码。
