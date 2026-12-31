---
name: yaw-energy-loss
display_name: "风向扇区合成与偏航损失"
version: "1.0.0"
description: "Estimate yaw losses from supplied cosines and rank sectors by recoverable value."
description_zh: "按风向扇区时数合成电量，估算偏航损失并按理论可回收价值排序。"
---
# 风向扇区合成与偏航损失

适用于已有同一统计期、互不重叠的扇区时数和对齐余弦的风电复核。
仅作辅助测算，不构成最终审计结论或收益承诺。请使用脱敏标识。

## 使用示例

在仓库根目录执行。将下方 JSON 另存为 UTF-8 的 `input.json` 即可使用第三条命令。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

`--demo` 和 `--input <path.json>` 必须二选一。`--format json|md` 默认 md。
有效输入返回 0。加 `--strict-exit` 后任一扇区 CRITICAL 返回 2，仍输出完整报告。
演示包含三种等级，第一条命令返回 2。参数或输入无效返回 1，错误写入标准错误。

```json
{
  "exponent": 2,
  "warning_pct": "5",
  "critical_pct": "10",
  "sectors": [
    {"id":"A","hours":3,"baseline_kwh_per_hour":100,"cosine":"0.8","tariff":"0.50"},
    {"id":"B","hours":1,"baseline_kwh_per_hour":80,"cosine":1,"tariff":"0.60"}
  ]
}
```

示例中 A 权重为 0.75000000，偏航后每小时 64.00 kWh，损失率 36.00%，等级 CRITICAL。
B 为 OK。合计基准 380.00 kWh，偏航后 272.00 kWh，损失 108.00 kWh，理论可回收价值 54.00 元。

## 输入与边界

仅接受列出的字段，禁止重复键。数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 20 位，
小数部分可省略或为 1 至 18 位，使用 ASCII 数字。负零归零。拒绝布尔值、科学计数法、
非有限数、空白及控制字符。位数、条数和指数上限为计算规格。

|位置|字段|要求|
|---|---|---|
|根对象|exponent|必填，1 至 64 的整数，允许等值小数|
|根对象|sectors|必填，1 至 10000 个扇区对象|
|根对象|warning_pct、critical_pct|可选，默认 5、10，单位为百分数，0 < 预警 < 严重 ≤ 100|
|扇区|id|必填，区分大小写且唯一，1 至 64 个 Unicode 字母数字、下划线或连字符|
|扇区|hours|必填，时数 > 0|
|扇区|baseline_kwh_per_hour|必填，基准每小时电量 ≥ 0，单位 kWh/h|
|扇区|cosine|必填，给定对齐余弦，闭区间 [0,1]|
|扇区|tariff|必填，电价 ≥ 0，单位元/kWh|

默认及自定义阈值均为 **拟议 / PENDING_POLICY_PARAM**，需另行确认。

|扇区损失率|level|
|---|---|
|低于预警值|OK|
|达到预警值且低于严重值|WARNING|
|达到或超过严重值|CRITICAL|

## 计算与 JSON 输出

- 根对象包含 title（标题）、policy（阈值标记）、disclaimer（辅助声明）、exponent（整数）、warning_pct、critical_pct、total_hours（总时数）、totals（汇总对象）、sectors（排序后的数组）。
- sectors 每项保留五个输入字段，增加 rank（从 1 起的整数）、weight（时数除以总时数）、adjusted_kwh_per_hour（基准每小时电量乘以 cosine 的 exponent 次幂）、loss_pct（损失电量占基准电量的百分数，基准为零时记 0）、level 及下表四项。
- totals 仅含下表四项，分别汇总所有扇区。时数已计入电量，无需再乘权重。

|字段|扇区计算|
|---|---|
|baseline_kwh|基准每小时电量 × 时数|
|adjusted_kwh|偏航后每小时电量 × 时数|
|lost_kwh|基准电量减偏航后电量|
|recoverable_value|损失电量 × 该扇区电价，单位元|

除 exponent 和 rank 外，数值均输出为十进制字符串。输入回显和总时数去掉无意义尾零。
weight 保留 8 位小数，其余计算结果保留 2 位，采用 ROUND_HALF_UP。
先按未舍入值汇总、判断等级及按价值降序排列，同值按 id 的 Unicode 码点升序排列。
独立舍入可能使明细显示值之和与汇总略有差异。

模型假设偏航损失均可恢复，未扣除调整成本，未校验原始风向、时段覆盖或实测功率。

## 资源索引

- `engine.py` 提供命令行、脱敏演示及报告。
- `test_engine.py` 验证计算、输入边界、文档示例及命令行行为。
