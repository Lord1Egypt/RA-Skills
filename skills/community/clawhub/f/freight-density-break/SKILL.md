---
name: freight-density-break
display_name: "货运等级密度断点核费"
version: "1.0.0"
description: "Classify a shipment by density, compare actual and higher weight breaks, and check an optional invoice."
description_zh: "按整票密度判级，对比实重和更高重量断点的保底运费，核对可选账单。"
---
# 货运等级密度断点核费

适用于按磅、英寸、百磅费率报价的整票货物。分档、费率、最低收费及示例均为拟议 / PENDING_POLICY_PARAM。
仅供辅助核费，不构成最终审计结论。使用前核实承运方是否允许按更高断点计费。
所有金额使用同一币种，不计算税费、附加费、独立分件计价或整百磅进位。

## 使用示例

在技能目录下用 Python 3.10+ 运行。将下方 JSON 保存为 input.json，或用 --input - 从标准输入读取。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 必选其一。--format 可选 json（默认）或 md。
输入错误返回 1，错误写入标准错误流。成功返回 0，启用 --strict-exit 时有 CRITICAL 返回 2。
演示账单为 120.00，触发冲突。以下示例账单相符，返回 0。

```json
{
  "pieces": [
    {"id":"P1","count":2,"length_in":48,"width_in":36,"height_in":24,"unit_lb":240}
  ],
  "bands": [
    {"class_id":"A","lower":0,"upper":10,
     "breaks":[{"lower":0,"upper":null,"rate":32}]},
    {"class_id":"B","lower":10,"upper":null,
     "breaks":[{"lower":0,"upper":500,"rate":25},
               {"lower":500,"upper":1000,"rate":20},
               {"lower":1000,"upper":null,"rate":12}]}
  ],
  "minimum":"105.00",
  "invoice":"105.00"
}
```

两件共 48 ft³、480 lb，密度 10 lb/ft³，命中 B 档。实重、500 lb、1000 lb 保底后分别为 120.00、105.00、120.00，选 500 lb。

## JSON 输入

UTF-8 对象，除 invoice 外示例字段全部必填，不接受多余字段或重复键。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 24 位，小数部分最多 12 位。
拒绝布尔值、指数、非有限值、空白、正号和负数，负零按零处理。
标识符为 1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字。

|字段|含义与约束|
|---|---|
|pieces[]|非空，id 在数组内唯一，count 为正整数，length_in、width_in、height_in 为单件英寸尺寸，unit_lb 为单件磅重，均须大于零|
|bands[]|非空，class_id 在数组内唯一，lower、upper 为密度界限，单位 lb/ft³|
|bands[].breaks[]|非空，lower、upper 为重量界限，单位 lb，rate 为每百磅正费率|
|minimum、invoice|最低收费、可选账单，非负，最多两位小数|

## 判定与边界

整票体积等于各行件数乘长宽高之和除以 1728。总磅重为各行件数乘单件磅重之和。
按总磅重除以总体积判级，实际使用交叉相乘避免舍入误判。所有区间表均从零起，
左闭右开、严格递增、首尾相接，只有末档 upper 必须为 null。任一表缺档、重叠或倒序均拒绝。

|条件|处理|
|---|---|
|密度或实重低于、等于、高于下一档下限|低于时留在本档，等于时进入下一档，高于时取已达到的最大下限|
|重量断点小于或等于实重|仅保留实重候选，使用实重所在档费率|
|重量断点大于实重|逐档以该断点磅数及其自身费率计费|
|原费低于、等于或高于最低收费|原费按计费磅数 ÷ 100 × 费率计算，ROUND_HALF_UP 到分，低于时补至最低，否则保留原费|
|保底后同价|优先较低计费磅数|
|账单低于或高于最优费用|CRITICAL，等于或未提供时无告警|

## JSON 输出

成功报告为对象，数值均为普通十进制字符串，金额固定两位小数。

|字段|内容|
|---|---|
|policy、disclaimer|拟议参数标记、辅助核费声明|
|count、weight_lb、volume_ft3、density_pcf|总件数、总磅重、总体积、密度。后两项展示按 ROUND_HALF_UP 保留 12 位小数，极小值扩展至至少 12 位有效数字，去尾零|
|class_id、lower_pcf、minimum|命中等级、密度下限、最低收费|
|candidates[]|按重量升序，首项为实重。每项含 billed_lb 计费磅数、cwt 百磅数、rate 费率、base 原费、charge 保底后费用|
|best|最优候选对象，与 candidates 元素同结构|
|invoice|账单金额，未提供为 null|
|alerts[]|无冲突为空数组，否则含一项，level 为 CRITICAL，code 为 INVOICE_CONFLICT，message 为中文说明|

## 资源索引

- engine.py 提供命令行、校验、核费与报告。
- test_engine.py 提供标准库 unittest 回归测试。
