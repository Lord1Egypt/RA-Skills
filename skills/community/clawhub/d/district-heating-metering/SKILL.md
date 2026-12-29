---
name: district-heating-metering
display_name: "集中供热热量计量与分摊"
version: "1.0.0"
description: "Offline interval heat balance and cent-conserving allocation of district heating charges."
description_zh: "按区间质量流量和焓差核算供热量，检查缺读、公损与分户费用。"
---
# 集中供热热量计量与分摊

适用于单一结算期热平衡复核、分户计费试算及缺读排查。仅作辅助试算，须由专业人员复核，不作为最终结算或审计结论。
价格、分摊规则、舍入顺序及公损率上限均为**拟议 / PENDING_POLICY_PARAM**，不内置地方标准。

## 使用示例

在技能目录执行。输入源二选一，`--format json|md` 默认 md，`--strict-exit` 可选，`-h` 或 `--help` 查看帮助。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input period.json --format json --strict-exit
```

演示公损率超过上限，严格模式返回 2。以下内容作为 period.json 时返回 0。

```json
{
  "intervals": [
    {"start":"2025-01-01T00:00:00","end":"2025-01-01T01:00:00",
     "flow_kg_s":10,"supply_kj_kg":340,"return_kj_kg":240}
  ],
  "users": [
    {"id":"A","area_m2":80,"metered_gj":1.44},
    {"id":"B","area_m2":120,"metered_gj":1.8}
  ],
  "fixed_yuan":"20.01",
  "price_yuan_gj":"28.5",
  "fixed_by":"area",
  "loss_by":"area",
  "loss_limit_pct":10
}
```

供热 3.6 GJ，已读 3.24 GJ，公损 0.36 GJ，公损率恰为 10%。变动费 102.60 元，合计 122.61 元。A、B 分别承担 53.14、69.47 元。

## 输入约定

UTF-8 JSON 对象，可带 BOM。除 metered_gj 外均必填，拒绝重复键、额外字段和控制字符。
数值可用 JSON 数或普通十进制字符串，非负，整数部分 1 至 18 位，最多 6 位小数。拒绝布尔、指数、非有限值及空白，负零按零处理。两个数组各限 1 至 100000 项。

|字段|含义及约束|
|---|---|
|intervals[]|按时间排列的连续区间，首尾界定本期|
|start、end|同一固定时区的 YYYY-MM-DDTHH:MM:SS，左闭右开，开始早于结束|
|flow_kg_s|区间平均质量流量 kg/s|
|supply_kj_kg、return_kj_kg|区间代表性供、回水焓 kJ/kg，供水焓不得低于回水焓|
|users[]|本期全量分户清单|
|id|唯一字符串，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字，区分大小写|
|area_m2|正面积，平方米|
|metered_gj|本期分户耗热量 GJ，省略或 null 表示缺读，零为有效读数|
|fixed_yuan、price_yuan_gj|全期固定费总额（元，最多两位小数）、热价（元/GJ）|
|fixed_by|area 按面积或 equal 均分|
|loss_by|area 按面积或 metered 按分户计量|
|loss_limit_pct|公损率上限，0 至 100，10 表示 10%|

## 规则与边界

逐段热量 GJ = 秒数 × 流量 × (供水焓 − 回水焓) ÷ 1000000。全期供热量为区间之和。
完整读数下将供热量减分表合计的非负余额全部视作待分公损。公损率以供热量为分母，精确比较后展示至多六位小数。

|条件|处理|
|---|---|
|缺读或已读合计 > 供热量|CRITICAL，分别报 MISSING_READING、METER_CONFLICT，可并报，暂停分摊|
|已读合计 = 正供热量|公损为零|
|已读合计 < 供热量且按计量分损时总权重为零|CRITICAL，NO_LOSS_BASIS，暂停分摊|
|公损率 < 或 = 上限|无超限提示|
|公损率 > 上限|CRITICAL，LOSS_EXCEEDED，有有效权重时保留试算|
|完整读数且供热量和已读均为零|WARNING，ZERO_DELIVERY，仍分固定费|
|输入错误、负量、时间倒序、重叠或断档|标准错误流提示，退出 1|

变动费总额按供热量 × 单价取到分，再按分户计量加精确公损份额的比例分配。
按户号 Unicode 码点升序，对累计权重对应的累计金额执行 Decimal ROUND_HALF_UP，相邻累计值相减得到户额。两项费用独立守恒。
公损同法分到小数点后 18 位 GJ，展示尾差不参与计费。无 CRITICAL 或未启用严格模式时有效输入返回 0，严格模式遇 CRITICAL 返回 2。

## 输出约定

JSON 根对象包含以下字段。所有量值均为十进制字符串，金额固定两位，其余去尾零。Markdown 展示相同口径的中文摘要与明细。

- title、policy、disclaimer 为名称、拟议标记和复核声明。
- fixed_by、loss_by、loss_limit_pct、fixed_yuan、price_yuan_gj 为本期参数。
- intervals[] 包含 start、end、seconds（秒）、flow_kg_s、delta_kj_kg（焓差）、gj（区间热量）。
- delivered_gj、known_gj 为供热与已读合计，missing_ids 为缺读户号数组。
- loss_gj、loss_pct 为公损与百分数。缺读或计量冲突时两者为 null，零供热时公损率为 null。
- variable_yuan、total_yuan 为变动费和总费用。暂停时均为 null，allocations 为空数组。
- allocations[] 包含 id、area_m2、metered_gj、loss_gj、billed_gj（分户计量加分摊公损）、fixed_yuan、variable_yuan、total_yuan。
- alerts[] 包含 level（WARNING 或 CRITICAL）、code（见边界表）、message（中文提示），无提示时为空数组。

## 限制

仅处理离线输入。须人工确认清单完整、读数同周期、时区无跳变、流量与焓差相匹配。无法识别整户漏报、仪表误差或区分实际管损与其他差额，不插补读数。

## 资源索引

- `engine.py` 提供命令行、核算与报告。
- `test_engine.py` 覆盖边界、守恒、文档示例及命令行退出码。
