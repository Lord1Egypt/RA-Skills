---
name: experience-rating-credibility
display_name: "保险经验费率与信度加权"
version: "1.0.0"
description: "Blend trended loss cost with a manual pure premium and compare the gross indication with a quote."
description_zh: "按暴露年数和信度常数加权经验成本与手册纯保费，复核报价是否低于指示毛费率。"
---
# 保险经验费率与信度加权

适用于续保报价复核、经验损失分析和参数敏感性试算。仅作辅助测算，不构成最终审计或承保定价结论。
输入参数与低报价预警规则均为拟议 / PENDING_POLICY_PARAM，须另行确认。

## 使用示例

在技能目录运行，以下 JSON 可保存为 input.json。

```json
{
  "e": 100,
  "losses": [
    {"id": "A", "amount": 6000, "trend_factor": "1.1"},
    {"id": "B", "amount": 4000, "trend_factor": "0.95"}
  ],
  "M": 80,
  "K": 50,
  "quoted_rate": 110,
  "x": "0.2"
}
```

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

示例与演示相同。调整后损失为 10400，观察成本为 104，加权纯保费为 96，指示毛费率为 120，报价差额为 -10。第二条命令返回 2。

--demo 与 --input 路径必选其一。--format 可选 json 或 md，默认 md。--strict-exit 使 CRITICAL 返回 2，其他有效报告返回 0。未启用时有效报告均返回 0。参数或输入无效时向标准错误输出错误并返回 1。-h 或 --help 显示帮助。

## JSON 输入

UTF-8 对象，可带 BOM。两层对象字段均必填且不允许多余或重复键。
数值接受 JSON 数字或相同写法的十进制字符串，整数部分最多 30 位，小数部分最多 18 位。禁止指数、前导加号、多余前导零、空白、布尔值和非有限值。负零按零处理。

|字段|类型与边界|
|---|---|
|e|数值，暴露年数 > 0，可为小数|
|losses|数组，空数组表示已确认无损失|
|losses[].id|非空、区分大小写的唯一字符串，无首尾空白、C0、DEL、C1、行或段分隔符、孤立代理码|
|losses[].amount|数值，损失金额 ≥ 0|
|losses[].trend_factor|数值，趋势乘数 > 0，1 表示不调整|
|M|数值，每暴露年手册纯保费 ≥ 0|
|K|数值，信度常数 ≥ 0，单位与 e 相同|
|quoted_rate|数值，每暴露年报价 ≥ 0|
|x|数值，费用占毛费率的比例，0 ≤ x < 1|

所有金额须同币种、同口径。工具不估计趋势、核实记录完整性或校准 K。

## 规则与 JSON 输出

结果为单个对象。除整数 loss_count 外均为字符串。Decimal 精度 256，数值展示按 ROUND_HALF_UP 保留最多 18 位小数，去尾零，零写作 0。比较使用未舍入的交叉乘积，显示差额为零时仍以 comparison 为准。

|字段|含义|
|---|---|
|title, policy, disclaimer|技能标题、拟议标记、辅助测算声明|
|e, M, K, x, quoted_rate|规范化输入|
|loss_count, trended_losses|损失笔数、逐笔 amount × trend_factor 的合计 S|
|observed_cost|C = S / e|
|credibility|Z = e / (e + K)，K 为零时等于 1|
|blended_pure_premium|Z × C + (1 − Z) × M，等价于 (S + K × M) / (e + K)|
|indicated_gross_rate|加权纯保费 / (1 − x)|
|quote_gap|报价减指示毛费率|
|comparison, level|报价相对指示毛费率的方向、风险级别|

|报价边界|comparison|level|
|---|---|---|
|低于|BELOW|CRITICAL|
|等于|EQUAL|OK|
|高于|ABOVE|OK|

## 资源索引

- engine.py 提供命令行、计算与中文报告。
- test_engine.py 覆盖公式、输入校验、文档示例和退出码。
