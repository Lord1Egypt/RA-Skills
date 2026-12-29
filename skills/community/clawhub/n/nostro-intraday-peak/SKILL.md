---
name: nostro-intraday-peak
display_name: "日内清算流动性峰值测算"
version: "1.0.0"
description: "Net simultaneous settlements, locate the first cumulative debit peak and integrate credit line excess to close."
description_zh: "对同日流水按分钟轧差，计算累计净借记峰值、首次谷底、透支峰值和超额占用积分。"
---
# 日内清算流动性峰值测算

适用于单账户、单币种、同一时区的日内清算复盘。仅作辅助测算，须人工复核，不构成最终审计结论。
授信额度及收盘时点均为拟议 / PENDING_POLICY_PARAM，需人工确认。无内置业务阈值。

## 使用示例

在仓库根目录运行。后两条命令读取用户提供的 `input.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format md
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
有效输入默认退出 0。加 `--strict-exit` 后有 CRITICAL 返回 2，正常或仅 WARNING 返回 0。
输入或参数错误返回 1，错误写入标准错误流。`-h` 或 `--help` 查看帮助。

示例 input.json 与内置演示相同。

```json
{
  "opening_cash": "1000",
  "credit_line": "500",
  "close_time": "17:00",
  "settlements": [
    {"id": "A", "time": "09:00", "amount": "200"},
    {"id": "B", "time": "15:00", "amount": "-2200"},
    {"id": "C", "time": "15:00", "amount": "300"},
    {"id": "D", "time": "16:00", "amount": "100"},
    {"id": "E", "time": "17:01", "amount": "800"}
  ]
}
```

15:00 首次达到累计净借记峰值 1700.00 元，透支峰值 700.00 元，收盘余额 -600.00 元。
两段超额占用合计 200 × 60 + 100 × 60 = 18000.00 元·分钟。
触发 LATE_EVENT 与 LINE_EXCEEDED，严格模式退出 2。

## 输入约束

UTF-8 JSON 对象，可带 BOM。以下字段均必填，各层禁止多余字段或重复键。

|字段|类型与含义|
|---|---|
|opening_cash|非负金额，00:00 入账前现金|
|credit_line|非负金额，允许透支额度|
|close_time|字符串，00:01 至 23:59|
|settlements|流水对象数组，可空，按 time 非递减排列，含迟到流水|
|settlements[].id|区分大小写的唯一字符串，1 至 128 字符，无首尾空白、C0、DEL、C1、行或段分隔符、孤立代理码位|
|settlements[].time|字符串，00:00 至 23:59，与收盘时刻均为两位小时及两位分钟 HH:MM|
|settlements[].amount|有符号金额，入账为正，出账为负，允许零|

金额单位为元，接受 JSON 数字或普通十进制字符串。可带前置负号，整数部分 1 至 30 位，
可选小数部分 1 至 6 位，仅用半角数字。拒绝布尔值、非有限数、科学计数法和空白。负零归零。

## 规则与边界

同分钟先合并再更新余额。累计净流量从零开始，累计净借记峰值为累计净流量最小值的相反数（下限零）。
首次谷底取首次达到该正峰值的时刻。余额等于期初现金加累计净流量。透支为负余额的绝对值，余额非负时为零。
每段按入账后超额乘至下一有效时刻或收盘的分钟数求和。全程用 Decimal 原值判断，仅展示时 ROUND_HALF_UP 保留两位。

|条件|处理|
|---|---|
|时刻早于 / 等于 / 晚于收盘|正常计入 / 计入且持续零分钟 / 排除并报 WARNING LATE_EVENT|
|透支小于 / 等于 / 大于额度|无超额 / 无超额 / 按差额积分，全日报一次 CRITICAL LINE_EXCEEDED|
|峰值相同|保留第一次，不覆盖|
|任意 ID 重复，含迟到流水|CRITICAL DUPLICATE_ID，暂停全部测算，仍检查迟到与输入合法性|
|时刻倒序或字段无效|输入错误，不生成报告|

收盘瞬时超额或展示舍入后超额为零仍可能告警。无法识别分钟内先后顺序，不推断跨日、汇率、实际授信或清算完成情况。

## 输出结构

JSON 金额及元·分钟均为两位小数字符串。Markdown 用中文展示相同结论。

|字段|类型及含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议参数标识、人工复核声明|
|opening_cash、credit_line、close_time|期初现金、额度、收盘时刻字符串|
|alerts|数组，每项含字符串 level（WARNING 或 CRITICAL）、code（见边界表）、message（中文说明，流水序号从 1 起）|
|summary|汇总对象，重复 ID 时为 null|
|summary.peak_debit、summary.first_trough|累计净借记峰值、首次谷底 HH:MM 字符串（峰值为零时为 null）|
|summary.peak_overdraft、summary.closing_cash、summary.excess_cash_minutes|透支峰值、收盘余额、超额占用积分|
|timeline|按时刻排列的数组，重复 ID 或无有效流水时为空|
|timeline[].time、net、balance、excess、minutes|每项依次为时刻字符串、净入账、余额、超额、持续分钟整数|

## 资源索引

- `engine.py` 提供命令行、测算及报告。
- `test_engine.py` 包含边界、异常、示例和命令行回归测试。
- `SKILL.md` 提供输入输出契约和使用示例。
