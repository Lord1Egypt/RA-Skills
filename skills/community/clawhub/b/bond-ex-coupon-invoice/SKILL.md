---
name: bond-ex-coupon-invoice
display_name: "债券除息交割净全价核算"
version: "1.0.0"
description: "Compute actual-day accrual, clean and dirty amounts, and check declared coupon ownership."
description_zh: "按实际天数核算交割净价金额、带符号应计利息、全价金额并复核票息归属。"
---
# 债券除息交割净全价核算

适用于单个计息期的交割试算与归属复核。仅供辅助核算，不构成最终审计结论或交割指令。
业务口径均为拟议 / PENDING_POLICY_PARAM，无额外金额预警阈值。
使用前须核实实际除息安排。本工具不推算节假日、税费、登记日或跨期现金流。

## 使用示例

在仓库根目录运行，Python 3.10+，仅标准库。将下方 JSON 保存为 input.json。

```json
{
  "clean_quote": "99.85",
  "face": "100000",
  "coupon_cash": "1800",
  "period_start": "2024-01-01",
  "period_end": "2024-07-01",
  "ex_date": "2024-06-26",
  "settlement": "2024-06-26",
  "declared_owner": "seller"
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例已过 177 天，全期 182 天，净价金额 99850.00，应计 -49.45，全价金额 99800.55，票息归卖方，退出 0。
内置演示含正常记录及申报冲突，以上两条演示命令依次退出 0、2。

- `--demo` 与 `--input <path.json>` 必选其一。文件为 UTF-8，可带 BOM。
- `--format json|md` 默认 json。Markdown 报告在交割明细表和归属冲突列表中均用行内代码原样显示编号，
  保留 `_A_`、`-` 等编号中的符号。JSON 中的编号保持原值。帮助用 `-h` 或 `--help`。
- 输入或参数错误退出 1，错误信息写入标准错误。有效输入默认退出 0。
  加 `--strict-exit` 后任一 CRITICAL 退出 2，无冲突仍退出 0。

## 输入

根对象为单条记录，或仅含 `trades` 的对象，值为非空记录数组。
拒绝多余字段、重复键及重复编号。任一记录无效则整批拒绝。

|字段|约束|
|---|---|
|clean_quote|必填，每百元面值净报价，非负|
|face|必填，持仓面值总额（元），正数|
|coupon_cash|必填，该持仓整期票息总额（元），非负|
|period_start、period_end|必填，计息起日与止日，起日早于止日|
|ex_date、settlement|必填，除息日与交割日，均含起日、不含止日|
|id|批量必填，单条默认 single，1 至 64 个 ASCII 字母、数字、下划线或连字符，区分大小写|
|declared_owner|可选，申报归属 buyer（买方）或 seller（卖方）|

日期为 YYYY-MM-DD 公历字符串。金额与报价接受 JSON 数字或普通十进制字符串，
整数及小数部分各最多 60 位，字符串格式为 `-?[0-9]{1,60}(\.[0-9]{1,60})?`。
JSON 数字和数字字符串均拒绝科学计数。拒绝非有限值、布尔值及数字字符串中的额外空白。负零按零处理。
字段名和字符串值均不得包含 C0、DEL 或 C1 控制字符，即使使用 JSON 转义也会拒绝。

## 规则与边界

已过天数为交割日减起日，总天数为止日减起日，按实际日历天数计算。
按日票息 = 整期票息 × 已过天数 ÷ 总天数。净价金额 = 净报价 × 面值 ÷ 100。

|交割日|扣除额|票息归属|
|---|---|---|
|早于起日或达到、晚于止日|拒绝|无|
|期内且早于除息日|0|buyer|
|等于除息日|整期票息|seller|
|期内且晚于除息日|整期票息|seller|

带符号应计 = 按日票息 − 扣除额。全价金额 = 净价金额 + 带符号应计。
各金额独立在输出时按 ROUND_HALF_UP 保留两位，显示分项相加可能有分差。
负应计本身不告警。仅申报与推算归属不同触发冲突，仍列示试算值。

## JSON 输出

顶层 `title`、`policy`、`disclaimer` 为标题、拟议标记和免责声明字符串，
`results` 为按输入顺序排列的数组。每项包含以下字段。

|字段|类型与含义|
|---|---|
|id|字符串，记录编号|
|elapsed_days、period_days|整数，已过天数、总天数|
|clean_amount、prorated_coupon、coupon_deduction|两位小数字符串，净价金额、按日票息、扣除额（元）|
|signed_accrual、dirty_amount|两位小数字符串，带符号应计、全价金额（元）|
|coupon_owner、declared_owner|推算与申报归属，buyer 或 seller，未申报时后者为 null|
|alerts|空数组或含一个对象，level 为 CRITICAL，code 为 OWNER_CONFLICT，message 为中文说明|

## 资源索引

- `engine.py` 提供 CLI、内置演示、核算与报告。
- `test_engine.py` 覆盖日期边界、金额精度、归属冲突、文档示例与退出码。
