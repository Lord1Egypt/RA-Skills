---
name: performance-guarantee-draw
display_name: "履约保函分次减额与索付复核"
version: "1.0.0"
description: "Reconcile dated releases, demand reservations and linked payments for one guarantee."
description_zh: "按日及同日序号复核减额、索付占用与关联付款，提示超减和超付。"
---
# 履约保函分次减额与索付复核

适用于单份保函的减额生效、并发索付排序和分笔兑付复核。仅作辅助工具，不构成最终审计结论或付款指令。
处理口径及未确认阈值均为**拟议 / PENDING_POLICY_PARAM**。没有额外比例或宽限阈值。
有效性、生效日与已付款事实由使用方确认。工具不判断法律效力、期限、撤销或跨币种折算。

## 使用示例

在仓库根目录使用 Python 3.10+。将下例保存为 input.json。

```json
{
  "opening_limit": "100.00",
  "events": [
    {"id":"R1","date":"2026-01-01","seq":1,"type":"release","effective":true,"amount":"20"},
    {"id":"D1","date":"2026-01-02","seq":1,"type":"demand","valid":true,"amount":60},
    {"id":"P1","date":"2026-01-02","seq":2,"type":"payment","demand_id":"D1","amount":25}
  ]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

首例期末累计减额 20.00、预留 35.00、已付 25.00、可用 20.00，无预警。后两条演示含冲突。
`--demo` 和 `--input 路径` 必选其一，`--input -` 从标准输入读取 UTF-8 JSON，允许 BOM。
`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
正常及仅 WARNING 返回 0。CRITICAL 默认返回 0，加 `--strict-exit` 返回 2。输入或参数错误返回 1，错误写入标准错误流。

## 输入约定

所有对象字段严格匹配，禁止缺项、额外字段和重复键。根对象含以下两项。

- `opening_limit` 为非负期初额度，单位元。
- `events` 为事件数组，可空。按 `(date, seq)` 严格递增，不自动重排。

每笔必填 `id`（全局唯一）、`date`（公历 YYYY-MM-DD，减额按生效日）、`seq`（非负整数值，可次日重置）、
`type`（下表枚举）、`amount`（正数，元），另须填写对应的一个专属字段。
编号及引用区分大小写，限 1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、下划线或短横线。
数值接受普通 JSON 数字或同形字符串，整数部分最多 40 位，小数最多 12 位，无多余前导零。
拒绝布尔值作数值、指数、非有限值、空白和正号。负零归零，仍须满足正值要求。

## 规则与边界

|type|专属字段|小于上限|等于上限|超过上限|
|---|---|---|---|---|
|release|effective 布尔值为真，以上笔可用为限|减额|可用归零|CRITICAL OVER_RELEASE|
|demand|valid 布尔值为真，以上笔可用为限|全额预留|预留全部可用|只占可用，WARNING SHORTFALL|
|payment|demand_id 引用在先索付，以该笔剩余预留为限|部分转已付|结清该笔|CRITICAL OVER_PAYMENT|

- effective 为假产生 WARNING INEFFECTIVE_RELEASE，valid 为假产生 WARNING INVALID_DEMAND，均不入账。
- 未知、非索付或未来引用为输入错误。无效或已结清索付的预留为零。付款不占其他索付预留，也不恢复可用额度。
- CRITICAL 整笔暂不入账，继续按已入账余额复核。未入账差额不自动补记，须另核实际收付凭据。
- 每笔满足期初额度 = 累计减额 + 剩余预留 + 累计已付 + 可用余额。期末各索付余额之和等于剩余预留。
- 以 Decimal 原值判定边界，输出金额独立 ROUND_HALF_UP 至分，可能出现尾差或不足一分的冲突显示为零。

## JSON 输出

|字段|类型及含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议标记、辅助工具声明|
|opening_limit|期初金额，所有输出金额均为两位小数字符串|
|closing|对象，released 累计减额、reserved 剩余预留、drawn 累计已付、free 可用余额|
|reservations|对象，从索付编号映射至期末剩余预留，含零余额|
|ledger|逐笔数组，保留对应输入字段，seq 输出整数，amount 输出金额字符串，另含 applied 入账额、unapplied 未入账额和 closing 的四个同名逐笔余额字段|
|alerts|按事件顺序排列的数组，每项含字符串 id 事件编号、level 严重度、code 规则代码、message 中文说明，无预警为空数组|

## 资源索引

- `engine.py` 提供离线命令行、演示及 JSON 和中文 Markdown 报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
