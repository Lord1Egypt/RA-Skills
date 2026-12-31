---
name: legal-damage-mitigation
display_name: "替代采购损失抵减核算"
version: "1.0.0"
description: "Match dated cover lots to shortfalls and reconcile signed losses with one-time adjustments."
description_zh: "按日期和批次核算替代价差，分列未覆盖数量，核对费用、抵减及申报金额。"
---
# 替代采购损失抵减核算

适用于同一计量单位下的缺口补购、差价追踪和申报复核。仅供辅助核算，非最终审计结论或法律意见。
未确认限额均为拟议 / PENDING_POLICY_PARAM，不参与计算。不判断责任、证据效力或可赔范围，不推算未覆盖部分损失。

## 使用示例

从仓库根目录运行，第三条命令读取保存为 case.json 的下方示例。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md，`-h/--help` 查看帮助。
无效参数或输入返回 1，错误写入标准错误。有效输入默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无提示仍返回 0。
演示含未覆盖和申报冲突，估算 50.00 元，申报 60.00 元。

```json
{
  "shortfalls": [
    {"shortfall_id":"A","date":"2025-03-01","unit":"箱","quantity":"5.00","unit_price":20}
  ],
  "cover_lots": [
    {"shortfall_id":"A","lot_id":"Y","date":"2025-03-04","unit":"箱","quantity":4,"unit_price":19},
    {"shortfall_id":"A","lot_id":"X","date":"2025-03-02","unit":"箱","quantity":3,"unit_price":"22.50"}
  ],
  "incidentals": [{"cost_id":"F","amount":3}],
  "savings": [{"cost_id":"S","amount":"1.50"}],
  "recoveries": [{"cost_id":"R","amount":2}],
  "declared_claim":"5.00"
}
```

先取 X 的 3 箱，再取 Y 的 2 箱。精确价差额 7.5 − 2 = 5.5 元，估算 5.00 元，差额 0.00 元，无提示。

## JSON 输入

UTF-8 对象，可带 BOM。拒绝重复键、多余字段和缺项。除 declared_claim 外，以下顶层字段均为必填数组，行内字段全部必填。

|字段|每行字段与含义|
|---|---|
|shortfalls|至少一行。shortfall_id 唯一缺口编号，date 缺口日，unit 单位，quantity 缺口量，unit_price 原单价|
|cover_lots|shortfall_id 指向已有缺口，lot_id 全局唯一批次编号，date 采购日，unit 单位，quantity 批量，unit_price 替代单价|
|incidentals / savings / recoveries|依次为附带费用、节省、已获补偿。cost_id 跨三类唯一，amount 非负金额|
|declared_claim|可选标量，允许负数的申报额|

编号和单位为非空字符串，区分大小写，禁止首尾空白、C0、DEL、C1、行段分隔符和孤立代理码。所有单位须完全一致。
日期须为有效 YYYY-MM-DD。金额用元。数值可用 JSON 数字或十进制字符串（可选负号、ASCII 整数部分、可选小数点和小数位）。
拒绝布尔、科学计数和非有限值。输入绝对值小于 10 的 24 次方，数量和单价最多 6 位小数，费用和申报额最多 2 位。
这些是输入精度约束。数量严格为正，单价非负。

## 规则与边界

缺口按编号排序。每个缺口内部按采购日、批次编号升序匹配，编号按 Unicode 码点比较。每批仅归属指定缺口，余量不跨缺口调拨。

|比较|小于|等于|大于|
|---|---|---|---|
|采购日对缺口日|拒绝|可用|可用|
|批量对当前缺口余额|全取|恰好补足|只取余额，余量不计价|
|替代单价对原单价|负差|零差|正差|
|最终未覆盖量对零|不可能|无提示|WARNING / UNCOVERED|
|申报对估算|CRITICAL / CLAIM_CONFLICT|无冲突|CRITICAL / CLAIM_CONFLICT|

每批价差额 = 匹配量 ×（替代单价 − 原单价）。全案精确价差额加附带费用、减节省、减已获补偿，每笔仅计一次。
最终估算采用 Decimal ROUND_HALF_UP 舍入到分，保留负值。不同编号指向同一经济事项需人工排重。

## JSON 输出

数值均为定点字符串，数量、单价和精确值去尾零，结算金额固定两位，零无负号。Markdown 展示同一核算结果。

- policy、disclaimer、unit 分别为政策标记、辅助声明、统一单位。
- shortfalls 数组各项含 shortfall_id、date、quantity、unit_price、matched 已匹配量、uncovered 未覆盖量、lots 批次数组。
- lots 各项含 lot_id、date、quantity、unit_price、matched、unused 剩余量、unit_spread 单价差、exact_spread 本批精确价差额。
- costs 数组各项含 kind（对应费用数组名）、cost_id、amount。
- exact_spread 为全案精确价差额，incidentals、savings、recoveries 为各类合计，claim_estimate 为有符号估算额。
- declared_claim 为申报额，difference 为申报减估算，未申报时两者均为 null。
- alerts 数组各项含 level、code、message，等级和代码见边界表，无提示时为空数组。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI。
- `test_engine.py` 覆盖分摊、抵减、输入校验和 CLI。
- `SKILL.md` 提供字段约定和可复核样例。
