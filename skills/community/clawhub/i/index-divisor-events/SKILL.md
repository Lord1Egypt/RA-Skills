---
name: index-divisor-events
display_name: "指数成分调整除数连续性"
version: "1.0.0"
description: "Rebase a replacement basket, check a proposed divisor and isolate opening market movement."
description_zh: "换篮时重算除数，复核待核除数造成的点位偏差，分离开盘市场变动。"
---
# 指数成分调整除数连续性

仅作辅助测算，不构成最终审计结论或指数发布依据。所有偏差阈值均为拟议 / PENDING_POLICY_PARAM。
适用于单次调整。调用方须确保参考时点一致、开盘在调整生效后、价格与股数单位一致。
不接入行情，不核验时间或数据来源，不自动处理汇率、分红、停牌或其他公司行动。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 二选一。--input 接受 UTF-8 文件路径或 -（标准输入），允许 BOM。
--format 默认 json，可选 md。-h 或 --help 显示帮助。
输入或参数错误返回 1。成功默认返回 0，启用 --strict-exit 时仅 CRITICAL 返回 2。
内置演示的新除数为 1250，待核除数为 1100，触发 CRITICAL。

以下 input.json 返回 0，旧点位和换篮参考点位均为 100，新除数为 20，开盘为 105，市场变动为 5 点（500 bp）。

```json
{
  "old_divisor": "10",
  "old_basket": [
    {"id":"A","shares":100,"float_factor":"0.5","reference_price":20}
  ],
  "replacement_basket": [
    {"id":"B","shares":100,"float_factor":1,"reference_price":20,"opening_price":21}
  ],
  "proposed_divisor": "20",
  "warn_bps": "1",
  "critical_bps": "5"
}
```

## 输入约束

仅接受上述对象结构，禁止重复键和额外字段。除末尾三个顶层字段外全部必填。
数值用 JSON 数字或十进制字符串，整数部分 1 至 24 位，可带负号和 1 至 12 位小数。
仅用 ASCII 数字，禁止空白、指数、布尔、非有限值，负零归零。

|字段|约束|
|---|---|
|old_divisor、可选 proposed_divisor|旧除数、待核除数，均须为正|
|old_basket、replacement_basket|旧篮子、替换篮子，各 1 至 10000 行|
|id|1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、点、下划线或连字符，区分大小写，篮内唯一，跨篮可重复|
|shares、float_factor|正整数股数（允许整数值小数），流通因子大于 0 且不超过 1|
|reference_price、opening_price|正参考价，正开盘价仅替换篮子必填，旧篮子禁填|
|warn_bps、critical_bps|可选，默认分别为 1、5，须满足 0 ≤ 预警值 < 严重值，单位为基点|

## 输出与边界

JSON 顶层包含 title（标题）、policy（阈值标记）、disclaimer（辅助声明）、alerts（告警数组）及下表字段。
所有数值均为普通十进制字符串，末尾小数零省略。计算时不使用显示值。
ROUND_HALF_UP 保留最多 12 位小数，绝对值小于 0.000000000001 的非零数改保留 12 位有效数字。
Markdown 展示对应的中文表格和复核结果。

|字段|算法或含义|
|---|---|
|old_divisor、warn_bps、critical_bps|实际采用的旧除数与两档偏差阈值|
|old_float_value、replacement_reference_value、opening_float_value|分别为旧参考市值 O、新参考市值 R、新开盘市值 A，每项汇总价格 × 股数 × 流通因子|
|old_level、reference_level|旧点位 L = O / old_divisor，换篮参考点位按连续性恒等式等于 L|
|new_divisor|连续除数 D = R / L|
|opening_level、market_points、market_bps|A / D、(A − R) / D、(A − R) × 10000 / R|
|proposed_divisor、proposed_gap_bps|待核除数 P 与有符号偏差 (D / P − 1) × 10000，未传 P 时两项均为 null|

点位必须为正。仅待核除数参与偏差检查，开盘涨跌不触发告警。按未舍入偏差绝对值 x 分级。

|条件|alerts|
|---|---|
|未传 P 或 x ≤ warn_bps|空数组|
|warn_bps < x ≤ critical_bps|一项，level 为 WARN|
|x > critical_bps|一项，level 为 CRITICAL|

每项还含 code（DIVISOR_GAP）和 message（中文说明）。

## 资源索引

- engine.py 提供 CLI、脱敏演示、计算与报告。
- test_engine.py 提供数值边界、输入校验和 CLI 回归测试。
