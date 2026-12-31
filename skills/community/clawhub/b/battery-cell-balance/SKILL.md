---
name: battery-cell-balance
display_name: "串联电芯被动均衡时长"
version: "1.0.0"
description: "Estimate parallel passive bleed time and dissipated energy for series cells."
description_zh: "按容量、荷电比例、分流电流、占空比和平均电压估算并行均衡时长及耗散能量。"
---
# 串联电芯被动均衡时长

适用于串联电芯各自独立分流、同时开始且达标即停止的方案核算。
仅供辅助估算，不作为最终审计结论或设备控制依据。未模拟温升、调度互斥、外部充放电或参数漂移。

## 使用示例

在仓库根目录运行。以下输入与内置演示等价，可保存为 input.json。

```json
{
  "target_fraction": 0.8,
  "limit_hours": "3",
  "cells": [
    {"id":"A","capacity_ah":50,"initial_fraction":0.81,"bleed_a":"0.25","duty_fraction":1,"mean_voltage_v":3.6},
    {"id":"B","capacity_ah":50,"initial_fraction":0.82,"bleed_a":"0.25","duty_fraction":0.5,"mean_voltage_v":3.7}
  ]
}
```

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

A 移除 0.5 Ah，用时 2 h，耗散 1.8 Wh。B 移除 1 Ah，用时 8 h，耗散 3.7 Wh。
并行最长 8 h，总计 5.5 Wh。仅 B 超过示例拟议上限 3 h。以上命令依次返回 2、0、0。

- 必选其一 `--demo` 或 `--input <path.json>`（UTF-8，可带 BOM）。
- `--format json|md` 默认 md。使用 `-h` 或 `--help` 查看帮助。
- 默认成功返回 0。加 `--strict-exit` 时出现 CRITICAL 返回 2，否则返回 0。参数错误、文件错误或无效输入均返回 1，错误写入标准错误。

## 输入与边界

根对象只接受下列前三项，cells 内每个对象只接受其余六项。仅 limit_hours 可省略。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 40 位，可选小数部分 1 至 18 位，仅 ASCII 数字，可带负号。
拒绝科学计数法、布尔值、非有限数、重复键和额外字段。负零归零。

|字段|约束与含义|
|---|---|
|target_fraction|共同目标荷电比例，闭区间 [0,1]|
|cells|非空数组，按输入顺序返回|
|limit_hours|可选正数，单位 h，拟议 / PENDING_POLICY_PARAM，无默认上限|
|id|唯一非空字符串，区分大小写，无首尾空白、C0、DEL、C1、Zl、Zp 或孤立代理码位|
|capacity_ah|容量，正数 Ah|
|initial_fraction|初始荷电比例，闭区间 [0,1]，低于目标拒绝|
|bleed_a|导通时分流电流，非负 A|
|duty_fraction|占空比，闭区间 [0,1]|
|mean_voltage_v|分流期间平均电压，正数 V|

## 输出与规则

JSON 对象含 title（标题）、policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助声明）、
target_fraction、limit_hours（未设为 null）、cells、max_hours、total_dissipated_wh 和 alerts。
所有输出数值为普通十进制字符串，去掉小数末尾零。仅时长结果按 ROUND_HALF_UP 舍入到小数点后六位。

|cells 每项字段|计算规则|
|---|---|
|id|原电芯标识|
|removable_ah|容量 ×（初始比例 − 目标比例）|
|effective_a|分流电流 × 占空比|
|hours|余量为零时为零。余量为正时除以有效电流，有效电流为零则拒绝整份输入|
|dissipated_wh|需移除 Ah × 平均电压 V|

max_hours 取各电芯时长最大值，total_dissipated_wh 汇总各电芯耗散能量。
未设上限或未舍入时长小于等于上限时无告警。严格大于时，alerts 按输入顺序为每个越限电芯列出
`{"level":"CRITICAL","code":"HOURS_EXCEEDED","id":"B"}` 形式的对象，无告警为 []。
Markdown 展示相同的核算结果与时长核对结论。

## 资源索引

- `engine.py` 提供命令行、示例、校验、计算和报告。
- `test_engine.py` 提供标准库单元测试和命令行回归测试。
