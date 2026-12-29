---
name: rail-block-tariff
display_name: "铁路整列阶梯运价择优"
version: "1.0.0"
description: "Compare eligible block train tariff rows and report all lowest exact prices and phantom wagons."
description_zh: "按整列实际车数枚举可用运价行，比较补足起计车数后的总价，列出并列最低价行及虚计车数。"
---
# 铁路整列阶梯运价择优

适用于整列报价复核、允许跨档补足的方案比选。全部门槛及补足规则均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，须人工复核，不作为最终审计或结算依据。请核对实际运价表、费用口径及补足权限。
本工具不推断互斥档位上限、税费、运输能力或合同效力。

## 使用示例

在仓库根目录运行。将以下示例保存为本地 UTF-8 文件 input.json，可带 BOM。

```json
{
  "cases": [{
    "id": "试算甲",
    "actual": 48,
    "rows": [
      {"id": "A", "minimum": 40, "rate": 1200, "fee": 200, "allow_higher": false},
      {"id": "B", "minimum": 50, "rate": "1100.00", "fee": 300, "allow_higher": true},
      {"id": "C", "minimum": 60, "rate": 900, "fee": 100, "allow_higher": false}
    ]
  }]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例 A 行为 57800.00 元，B 行计费 50 车、虚计 2 车，总价 55300.00 元，最低价行为 B，排除 C。退出码为 0。
内置演示另含实际 48.5 车的冲突算例，严格模式返回 2。

必须二选一使用 `--demo` 或 `--input <path.json>`。`--format json|md` 默认 md。
Markdown 报告用行内代码显示算例标题中的 id、最低价行与排除行列表中的每个 id、表格中的行 id，以及整条告警消息。
例如将示例的 B 改名为 `__A__` 后，最低价行显示为 `__A__`，与 `A` 可区分。JSON 保留原始 id 和纯文本告警消息。
有效输入默认返回 0。启用 `--strict-exit` 时任一 CRITICAL 返回 2，无严重冲突返回 0。
文件、参数或输入结构错误均返回 1，错误写入标准错误流。

## JSON 输入

所有字段必填，拒绝额外字段、重复键及空数组。

|位置|字段|类型与约束|
|---|---|---|
|根对象|cases|算例对象数组|
|算例|id、actual、rows|标识、实际车数、运价行对象数组|
|运价行|id、minimum|标识、最低起计车数|
|运价行|rate、fee|非负单价（元/车）、非负固定费（元/列）|
|运价行|allow_higher|布尔值，实际车数不足时是否允许按本行最低车数计费|

id 为 1 至 64 个 Unicode 字母或数字、下划线、短横线组成的字符串，同一数组内区分大小写且唯一。
标识和数值字符串均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义传入的字符。
数值接受普通十进制 JSON 数字或数字字符串，整数部分 1 至 60 位，可带小数点和 1 至 30 位小数。
只用 ASCII 数字，可带负号，负零归零。拒绝布尔值、数值字符串中的空白和非有限值。
JSON 数字和数字字符串均禁止科学计数法（含 e 或 E）。车数必须大于零。

## 规则与边界

各行独立，可乱序或同门槛。对所有入选行计算计费车数 × 单价 + 一次固定费，虚计车数等于计费减实际。

|条件|处理|
|---|---|
|实际 < 最低且允许补足|计费取最低车数|
|实际 < 最低且禁止补足|排除本行|
|实际 = 最低|按实际计费，虚计为零|
|实际 > 最低|按实际计费，虚计为零|
|实际或任一最低车数非整数|FRACTIONAL_COUNT，整个算例暂停，连排除判定也跳过|
|无可用行|NO_ELIGIBLE_ROW，暂停该算例|

以上两类冲突均为 CRITICAL，不影响其他算例。使用 Decimal 按精确总价择优，保留全部并列行。
仅展示总价按 ROUND_HALF_UP 保留两位小数，显示同价不代表精确同价。

## JSON 输出

- 根对象含字符串 title、policy、disclaimer（标题、拟议标记、辅助工具声明）和数组 cases。
- 算例含 id、actual、candidates（入选行数组）、excluded（排除行 id 数组）、cheapest_ids（最低价行 id 数组）、alerts（冲突数组）。
- 入选行含 id、minimum、rate、fee、allow_higher，以及 billed（计费车数）、phantom（虚计车数）、exact_total（精确总价）、total（展示总价）。
- 冲突对象含字符串 level、code、message。暂停时 candidates 和 cheapest_ids 为空，无冲突时 alerts 为空。
- 各行及算例保持输入顺序。输出数值均为无指数十进制字符串，除 total 外移除小数尾零，allow_higher 保持布尔值。

## 资源索引

- engine.py 提供命令行、校验、计算与中文报告。
- test_engine.py 提供标准库 unittest 边界与命令行回归测试。测试在当前进程中运行，输入文件由内存模拟，无需在技能目录创建临时文件或目录。
