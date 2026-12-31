---
name: futures-daily-mark
display_name: "期货逐日盯市损益复核"
version: "1.0.0"
description: "Reconcile signed futures positions and fills against daily variation cash."
description_zh: "按结算价逐日复算期初仓和成交损益，结转净手数并核对现金差额。"
---
# 期货逐日盯市损益复核

适用于单一合约、固定乘数、同一币种的结算流水。仅作辅助复核，不构成最终审计结论或交易建议。

## 使用示例

在仓库根目录运行。必须二选一指定 `--demo` 或 `--input`。可选 `--format json|md`，默认 md。
`--strict-exit` 使总体 CRITICAL 返回 2，否则有效报告返回 0。输入或参数无效返回 1，错误写入标准错误。
`-h` 或 `--help` 查看帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

将以下内容存为 UTF-8 的 sample.json。首日期初仓赚 40.00，卖出成交赚 10.00，期末余 1 手。
次日应入账 -10.00，差额 +0.01，总体 WARN，严格模式返回 0。

```json
{
  "opening_contracts": 2,
  "prior_mark": "100",
  "multiplier": 10,
  "tolerance": "0.02",
  "days": [
    {
      "date": "2026-03-02",
      "settlement_mark": 102,
      "fills": [{"id": "F1", "contracts": -1, "price": 103}],
      "posted_cash": "50.00"
    },
    {
      "date": "2026-03-03",
      "settlement_mark": 101,
      "fills": [],
      "posted_cash": "-9.99"
    }
  ]
}
```

## JSON 输入

仅 tolerance 可省略。拒绝重复键、额外字段和缺失值。数值用普通十进制 JSON 数字或字符串，
整数部分 1 至 40 位，可带 1 至 20 位小数，字符串可带正负号。仅限 ASCII 数字，
拒绝空白、控制字符、布尔值、非有限值和指数记法。现金以元计，须为整分。

|层级|字段|约束|
|---|---|---|
|根对象|opening_contracts, prior_mark|期初整数净手数，多正空负，可为零。首日前结算价必填|
|根对象|multiplier, tolerance|正乘数，非负现金容差默认 0.00（拟议 / PENDING_POLICY_PARAM）|
|根对象|days|非空日记录数组|
|日记录|date, settlement_mark|严格递增的有效 YYYY-MM-DD 字符串，当日结算价必填|
|日记录|posted_cash, fills|实入账，收正付负。成交数组可为空|
|成交|id|全局唯一且区分大小写，1 至 64 个 ASCII 字母、数字、下划线或连字符|
|成交|contracts, price|非零整数手，买正卖负。成交价必填|

允许零价和负价。日期可跳过休市日，调用方负责确保交易日和成交完整。

## 规则与边界

- 期初仓损益 = 期初手数 ×（当日结算价 − 前结算价）× 乘数。
- 每笔损益 = 成交手数 ×（当日结算价 − 成交价）× 乘数。
- 期末手数 = 期初手数 + 全部成交手数。下日沿用期末手数和当日结算价。
- 应入账按期初仓及全部成交的未舍入损益之和用 ROUND_HALF_UP 保留两位。
  各项独立显示到分，显示值之和可能与合计相差几分。差额 = 实入账 − 应入账。

|差额绝对值|日状态|
|---|---|
|等于零|OK|
|大于零且小于容差|WARN|
|等于正容差|WARN|
|超过容差|CRITICAL|

总体取最严重日状态，跨日差额不抵销。容差无论默认或自定义均为拟议 / PENDING_POLICY_PARAM。
不处理费用、保证金划转、汇兑、换月或外部结算规则核验。请仅提供逐日盯市对应的现金。

## JSON 输出

以下字段均必有。除两个数组外均为字符串，金额固定两位，手数为整数字符串，价格和乘数去掉小数末尾零。

- 根对象含 title（标题）、policy（容差标记）、disclaimer（辅助声明）、multiplier、tolerance、status（总体）、days（日数组）。
- 每日含 date、opening_contracts、prior_mark、settlement_mark、opening_pnl（期初仓损益）、
  fills（成交数组）、fills_pnl（成交损益合计）、closing_contracts（期末净手数）、
  variation（应入账）、posted_cash、difference（差额）、status（日状态）。
- 每笔含 id、contracts、price、pnl（成交损益）。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行引擎与脱敏演示。
- `test_engine.py` 覆盖计算、输入校验、文档示例与命令行退出码。
