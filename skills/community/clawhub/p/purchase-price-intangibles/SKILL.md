---
name: purchase-price-intangibles
display_name: "客户关系超额收益估值"
version: "1.0.0"
description: "Estimate the present value of residual earnings from one existing customer cohort."
description_zh: "逐期计算存量客户留存收入，从经营收益中扣除调用方提供的资产贡献费用，计算税后超额收益现值，识别流失率越界及因子缺失。"
---
# 客户关系超额收益估值

适用于购买价分摊中单一存量客户群的情景测算。仅作辅助测算，不构成最终审计结论或正式估值意见。
参数与口径均为拟议 / PENDING_POLICY_PARAM，使用前须自行确认。

## 使用示例

Python 3.10+，在仓库根目录执行。将下方示例保存为 UTF-8 的 case.json。

~~~sh
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
~~~

~~~json
{
  "opening_revenue": "1000.00",
  "periods": [
    {"period": 1, "attrition": 0.1, "margin": "0.2", "asset_charge": 20, "tax_rate": "0.25", "discount_factor": "0.9"},
    {"period": 2, "attrition": "0.2", "margin": "0.2", "asset_charge": 20, "tax_rate": "0.25", "discount_factor": "0.9"}
  ]
}
~~~

示例留存收入为 900.00、720.00 元，现值为 108.00、83.70 元，customer_value 为 "191.70"，alerts 为空数组。
若删除首期的 `asset_charge`，则触发 `MISSING_FACTOR`，输出的 periods 为空数组，customer_value 为 null，严格模式返回 2。

- 必选其一，`--demo` 使用脱敏演示，`--input <path.json>` 读取文件（可含 BOM），`--input -` 读取标准输入。
- `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
- 正常返回 0。使用 `--strict-exit` 时 CRITICAL 返回 2，否则仍返回 0。演示第 3 期同时触发两类 CRITICAL。
- 参数、文件或输入无效时向标准错误输出诊断，返回 1。无效输入优先于业务告警。

## JSON 输入与边界

根对象仅含 opening_revenue 和 periods。各期仅接受下表中的 period 和五个因子。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 30 位，小数部分可选 1 至 12 位，仅允许 ASCII 数字、前置负号和小数点。
拒绝布尔值、指数、非有限数、控制字符、空白填充、重复键及未知字段。负零按零处理。比率 0.1 表示 10%。

|字段|含义及有效边界|异常处理|
|---|---|---|
|opening_revenue|期初收入，元，≥ 0|缺失或负数无效|
|periods|1 至 600 个逐期对象|空数组或超限无效|
|period|连续期次 ID，从 1 起，允许 1.00 等整数值|重复、乱序、跳期无效|
|attrition|当期流失率，0 全留存，1 全流失|小于 0 或大于 1 触发 ATTRITION_RANGE|
|margin|经营利润率，[0,1]|越界无效|
|asset_charge|调用方提供的当期资产贡献费用合计，元，≥ 0|负数无效|
|tax_rate|税率，[0,1]|越界无效|
|discount_factor|当期到估值日的直接折现乘数，(0,1]|零或越界无效|

五个因子任一缺键或为 null 触发 MISSING_FACTOR。空字符串为无效输入。
从首个 CRITICAL 期起停止计算，继续检查后续输入，不填补缺失值。

## 计算与 JSON 输出

根对象包含 title（技能名）、policy（拟议标记）、disclaimer（辅助声明）、opening_revenue（元）、
periods（有效前缀数组）、customer_value（各期现值先求和再舍入，遇 CRITICAL 为 null）及 alerts（告警数组）。
每条告警包含 level（CRITICAL）、code（上表或缺失因子代码）、period（整数）、field（因子名）、message（中文说明）。

|periods 输出字段|规则|
|---|---|
|period|整数期次|
|survival|初值 1，逐期乘以 (1 − attrition)，首期即扣流失|
|retained_revenue|opening_revenue × survival|
|operating_earnings|retained_revenue × margin|
|asset_charge|展示当期输入的费用，扣除时使用未舍入的输入值，即使客户已全部流失|
|residual|operating_earnings − asset_charge|
|after_tax|residual × (1 − tax_rate)|
|present_value|after_tax × discount_factor|

Decimal 全程计算，仅输出时 ROUND_HALF_UP。金额为两位小数字符串，存续率为十二位小数字符串。
明细显示值相加可能与合计有尾差。负收益保留并按同一税率处理，未判断税损能否抵扣。
不推算新增客户、终值、资产贡献费用或折现曲线，不核验参数来源。

## 资源索引

- `engine.py` 提供离线 CLI、示例和中文 Markdown 报告。
- `test_engine.py` 提供 unittest 边界、示例及 CLI 测试。
