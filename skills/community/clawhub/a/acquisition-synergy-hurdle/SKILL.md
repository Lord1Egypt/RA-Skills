---
name: acquisition-synergy-hurdle
display_name: "并购竞价协同盈亏平衡测算"
version: "1.0.0"
description: "Estimate steady per-period synergy needed to cover an acquisition premium and integration spend."
description_zh: "按分期爬坡与折现系数反推并购报价所需的稳态协同，核对预测是否覆盖门槛。"
---
# 并购竞价协同盈亏平衡测算

适用于报价复核和整合预算情景分析。仅作辅助测算，不构成最终审计结论或投资建议。
参数与预警规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json
python -X utf8 scripts/engine.py --input - --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，路径为 `-` 时读取标准输入。输入为 UTF-8，可带 BOM。
`--format` 取 `md`（默认）或 `json`。`-h` 或 `--help` 显示帮助。
成功默认返回 0，启用 `--strict-exit` 后仅 CRITICAL 返回 2。参数或输入错误返回 1，错误写入标准错误流。

以下 case.json 与演示等价。

```json
{
  "standalone_value": 10000000,
  "bid": 11200000,
  "integration_spend": 300000,
  "forecast_synergy": 800000,
  "ramp_factors": [{"period_id": 1, "factor": 0.5}, {"period_id": 2, "factor": 1}],
  "discount_factors": [{"period_id": 1, "factor": 0.9}, {"period_id": 2, "factor": 0.8}]
}
```

溢价加整合支出为 1500000.00 元，单位协同现值为 1.25，所需稳态协同为每期 1200000.00 元。
预测少 400000.00 元，净现值为 -500000.00 元，状态为 CRITICAL。

## JSON 输入

根对象和分期对象必须恰含所列字段，拒绝重复键。数值可为 JSON 数字或同语法的十进制字符串，
最长 40 个字符，仅允许 ASCII 数字、可选前导负号和可选小数部分。禁止多余前导零、指数、非有限值、空白、控制字符和布尔值。负零归零。

|字段|含义与范围|
|---|---|
|standalone_value|标的独立价值，元|
|bid|收购出价，元|
|integration_spend|估值时点一次性整合支出，元|
|forecast_synergy|预测稳态协同，元/期|
|ramp_factors|分期实现比例数组，factor ∈ [0,1]|
|discount_factors|各期直接折至估值时点的乘数数组，factor ∈ (0,1]|

四项金额非负，整数最多 24 位，小数最多 2 位。两数组等长，各 1 至 1000 期。
每项含 period_id（从 1 开始连续递增的整数值）和 factor，两者最多 12 位小数。
期号不可重复或错序，允许个别期爬坡为零。系数无需单调。

## 规则与边界

溢价 = 出价 − 独立价值。C = 溢价 + 整合支出。U = 各期爬坡系数与对应折现系数乘积之和。
U 为零时拒绝输入。每期最低非负稳态协同 H = max(C, 0) / U。折价足以覆盖支出时 H 为零。
以预测 F 乘 U 与 max(C, 0) 精确比较，展示舍入不参与判断。

|条件|status|严格退出码|
|---|---|---|
|F < H|CRITICAL|2|
|F = H|WARNING|0|
|F > H|OK|0|

仅覆盖输入期，假设各期等长、币种一致，不外推终值，不校验预测可实现性或折现依据。

## JSON 输出

单个对象。金额均为 ROUND_HALF_UP 保留两位的十进制字符串，系数及其合计为去尾零的精确十进制字符串。各项独立舍入，极小差额可显示为零。

|字段|含义|
|---|---|
|title, policy, disclaimer, status|中文标题、拟议标记、辅助工具声明、判断状态，均为字符串|
|standalone_value, bid, integration_spend, forecast_synergy|四项输入金额|
|premium, premium_plus_integration|带符号溢价、C|
|unit_synergy_pv, required_synergy|U、H|
|synergy_gap|F − H，负值表示不足|
|forecast_pv, net_pv|F × U、F × U − C|
|periods|按期排列的对象数组，每项含 period_id（JSON 整数）、ramp（实现比例）、discount（折现乘数）、discounted_ramp（两者乘积）|

## 资源索引

- `engine.py` 提供校验、计算和双格式报告。
- `test_engine.py` 覆盖分期、金额边界、文档样例与 CLI 行为。
