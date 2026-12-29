---
name: inventory-lifo-reserve
display_name: "后进先出存货层清算分析"
version: "1.0.0"
description: "Analyze annual LIFO layer changes, released costs and replacement cost differences."
description_zh: "按年度核算后进先出存货层增减、清算价差及期末重置价差。"
---
# 后进先出存货层清算分析

适用于单一存货池年度盘点、净增补层与清算复核。仅为辅助工具，须经人工复核，不构成最终审计结论。

## 使用示例

在本目录运行，示例输入文件名为 input.json。

~~~bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
~~~

~~~json
{
  "current_year": 2026,
  "current_cost": "12.50",
  "ending_units": 85,
  "review_limit": 50,
  "opening_layers": [
    {"year": 2023, "units": 100, "unit_cost": 8},
    {"year": 2024, "units": 30, "unit_cost": 11},
    {"year": 2025, "units": 20, "unit_cost": 13}
  ]
}
~~~

示例与 --demo 一致。依次释放 20、30、15，价差分别为 -10.00、45.00、67.50。
释放账面成本 710.00，重置成本 812.50，价差 102.50，期末储备估算 382.50。
2023 年超限，第一条命令返回 2，第二条返回 0。

--demo 与 --input 路径必选其一。--format 可选 json（默认）或 md。
有效输入默认返回 0。启用 --strict-exit 后，报告含 CRITICAL 时返回 2，无预警或仅有 WARNING 时返回 0。
参数错误、文件不可读、输入无效均优先返回 1，诊断写入标准错误，不输出报告。-h 或 --help 查看帮助。

## JSON 输入

UTF-8 对象，允许 BOM，拒绝重复键、未知字段及缺失必填项。
数值接受普通十进制 JSON 数字或字符串，整数部分 1 至 30 位，小数部分可选 1 至 12 位。
仅接受 ASCII 数字、可选前置负号及小数点。数值字符串不得含空白或控制字符（含 C0、DEL、C1）。
拒绝布尔值、非有限值及科学计数法（包括 JSON 数字和字符串）。负零按零处理。

|字段|要求|
|---|---|
|current_year|本期年份，1000 至 9999 的整数值|
|current_cost|非负当前重置单价|
|ending_units|期末数量，可含小数|
|opening_layers|期初数组，可为空。每项必填 year、units、unit_cost|
|year|与本期同格式，早于本期，按年份升序输入。年份须唯一，倒序检查优先于重复检查|
|units、unit_cost|期初数量及非负历史单价，允许零|
|review_limit|唯一可选字段，非负单层价差绝对值复核阈值，拟议 / PENDING_POLICY_PARAM，省略则关闭|

## 规则与边界

|条件|结果|
|---|---|
|任一相邻年份下降、本期或未来期初层、负单价或负阈值|输入无效，两种模式均返回 1。即使下降的年份曾出现过（如 2020、2021、2020）也适用|
|输入有效但年份相等（如 2020、2020）或任一数量小于零|CRITICAL，DUPLICATE_YEAR 或 NEGATIVE_UNITS，暂停计算。默认返回 0，启用 --strict-exit 返回 2|
|期末量大于期初合计|净增量按当前单价新增本期层|
|两者相等|保留原层，无新增或清算|
|期末量小于期初合计|WARNING LIQUIDATION，从最新层逐层释放至差额归零|
|未舍入单层价差绝对值大于 review_limit|追加 CRITICAL REVIEW_LIMIT，保留计算结果。小于或等于均不追加|

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记和复核声明。current_year、current_cost、ending_units、review_limit 回显规范值，未设阈值为 null。
- alerts 为预警对象数组，每项含 level、code、message（均为字符串）。无预警为空数组。
- layers 按年份降序列出全部层，含耗尽层。每项含 year、unit_cost、opening_units、added_units、released_units、ending_units（年份、单价、期初量、新增量、释放量、结余量）及下列四个金额。
- released_cost 为释放量乘历史单价，replacement_cost 为释放量乘当前单价，difference 为后者减前者，ending_cost 为结余量乘该层单价。
- summary 含 opening_units、added_units、released_units 及上述四个金额的合计，另含 ending_replacement_cost（期末量乘当前单价）、ending_reserve（期末重置成本减期末账面成本）。暂停时 summary 为 null，layers 为空数组。
- 输出数值均为十进制字符串。年份、数量和单价及阈值去掉末尾小数零。金额按原值分别汇总后以 ROUND_HALF_UP 保留两位，显示分项之和可能有尾差。

数量单位和币种须统一。仅分析年度净变动，无法还原期内购销顺序。期末储备以当前重置单价估算，不能替代实际先进先出估值或税务判断。

## 资源索引

- engine.py 提供 Python 3.10+ 标准库命令行及内置示例。
- test_engine.py 提供 unittest 边界、文档与命令行测试，在当前进程内调用 main 验证退出码。
