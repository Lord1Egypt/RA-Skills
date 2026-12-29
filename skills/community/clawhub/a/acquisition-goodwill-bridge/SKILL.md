---
name: acquisition-goodwill-bridge
display_name: "并购商誉与廉价购买差额复核"
version: "1.0.0"
description: "Reconcile acquisition consideration and equity interests against identifiable net assets and flag negative residuals."
description_zh: "汇总同一估值日的可辨认资产与承担负债，测算商誉，提示复核廉价购买差额。"
---
# 并购商誉与廉价购买差额复核

适用于并购估值底稿勾稽、商誉试算及廉价购买差额筛查。仅作辅助复核，不构成最终审计意见或入账依据。

## 使用示例

在技能目录使用 Python 3.10+。将下列 JSON 保存为 UTF-8 文件 `case.json`。

```json
{
  "valuation_date": "2026-03-31",
  "consideration": {"amount": "720000.01", "valuation_date": "2026-03-31"},
  "minority_interest": {"amount": 90000, "valuation_date": "2026-03-31"},
  "prior_stake": {"amount": 50000, "valuation_date": "2026-03-31"},
  "assets": [
    {"id": "设备", "amount": 700000, "valuation_date": "2026-03-31"},
    {"id": "存货", "amount": 340000, "valuation_date": "2026-03-31"}
  ],
  "liabilities": [
    {"id": "应付款", "amount": 200000, "valuation_date": "2026-03-31"}
  ]
}
```

```bash
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件的净资产为 840000.00 元，合计为 860000.01 元，商誉为 20000.01 元，退出码为 0。
内置演示差额为 -40000.00 元，触发 CRITICAL，默认退出 0，严格模式退出 2。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- `--strict-exit` 仅在 CRITICAL 时将成功输出后的退出码改为 2。参数或输入无效均返回 1，错误写入标准错误。

## 输入结构

根对象及子对象字段均必填，拒绝额外字段和重复键。

|根字段|类型及含义|
|---|---|
|valuation_date|真实日历日期字符串 YYYY-MM-DD|
|consideration|转移对价对象|
|minority_interest|少数股东权益公允价值对象|
|prior_stake|原持有股权公允价值对象|
|assets|可辨认资产公允价值明细数组，至少一项|
|liabilities|承担负债公允价值明细数组，可为空|

三个金额对象均含 `amount` 与 `valuation_date`，无相关权益时填零。明细对象另含 `id`。
每个估值日必须与根日期一致。编号在两个数组中全局唯一，区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、点、短横线或 U+4E00 至 U+9FFF 汉字。

金额单位统一为元。接受非负普通十进制 JSON 数字或同形字符串，整数最多 40 位，小数最多 2 位。
禁止多余前导零、正号、空白、布尔值、指数、非有限数及控制字符。负零归零。
使用 64 位精度 Decimal，按 ROUND_HALF_UP 量化到分。

## JSON 输出与边界

根字段为 `valuation_date`（估值日字符串）、`policy`（预警规则标记“拟议 / PENDING_POLICY_PARAM”）、
`disclaimer`（辅助复核声明字符串）、`amounts`（下表金额对象）和 `alerts`（预警数组）。
金额输出为字符串，零为 `"0"`，其他保留两位小数。

|amounts 字段|计算口径|
|---|---|
|assets_total、liabilities_total|分别汇总资产和负债|
|net_assets|资产合计减负债合计，可为负|
|consideration、minority_interest、prior_stake|对应输入金额|
|combined_value|对价加两项权益|
|residual|combined_value 减 net_assets|
|goodwill|差额正部|
|bargain_difference|差额负部的绝对值|

|residual|商誉|待复核差额|alerts|
|---|---:|---:|---|
|大于零|原差额|0|空数组|
|等于零|0|0|空数组|
|小于零|0|差额绝对值|一条对象，含 level（CRITICAL）、code（BARGAIN_REVIEW）、message（中文复核提示），均为字符串|

按差额符号判定，无额外可调阈值。请人工确认计量口径、明细完整性和同物异号情况。工具不独立估值，不自动确认收益。

## 资源索引

- `engine.py` 提供离线计算、输入校验与双格式报告。
- `test_engine.py` 覆盖计算边界、文档示例、异常输入和 CLI 退出码。
