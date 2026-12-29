---
name: grid-loss-factor
display_name: "配电馈线分段铜损测算"
version: "1.0.0"
description: "Integrate balanced three-phase feeder copper losses from coincident tap currents and flag coverage gaps."
description_zh: "按时段反向累加同相分接电流，核算分段铜损并检查时段缺口与负电阻。"
---
# 配电馈线分段铜损测算

适用于单电源放射状馈线的分段能耗复核。仅供辅助测算，须人工复核，不作为最终审计结论。
参数标记为 **拟议 / PENDING_POLICY_PARAM**。无内置损耗合格阈值。

## 使用示例

从仓库根目录运行，Python 3.10+，仅使用标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 使 CRITICAL 返回 2，否则报告返回 0。输入或参数无效始终返回 1，错误写入 stderr。
`-h` 或 `--help` 查看帮助。演示缺少 [2, 3) h，观测小计 8.316 kWh，严格模式返回 2。

```json
{
  "expected_hours": "2.5",
  "segments": [
    {"id": "S1", "resistance_ohm": "0.1"},
    {"id": "S2", "resistance_ohm": "0.5"}
  ],
  "intervals": [
    {"id": "T1", "start_h": 0, "hours": 2, "tap_a": {"S1": 10, "S2": 20}},
    {"id": "T2", "start_h": 2, "hours": "0.5", "tap_a": {"S1": 10, "S2": 0}}
  ]
}
```

首时段 S1、S2 电流依次为 30、20 A，铜损为 270、600 W。全期分段电量为 0.555、1.2 kWh，
total_kwh 为 "1.755"，largest_segment_ids 为 ["S2"]。

## 输入约定

UTF-8 JSON 对象，可带 BOM。所有字段必填，拒绝多余字段及重复键。
数值接受普通 JSON 数字或十进制字符串，两者均须匹配 `-?[0-9]{1,24}(\.[0-9]{1,12})?`。
负零归零，拒绝布尔、指数、非有限值和数值字符串中的空白。id 为 1 至 64 个 Unicode 字母数字、下划线或短横线，
区分大小写，段内和时段内各自唯一。id 和数值字符串均拒绝 C0、DEL、C1 控制字符。

|字段|类型与含义|
|---|---|
|expected_hours|正数，预期窗口从 0 h 开始|
|segments|非空数组，按电源至末端排列，每项含 id 和 resistance_ohm（每相 Ω）|
|intervals|按时间升序排列的数组，每项含 id、start_h（起点 h）、hours（时长 h）、tap_a|
|tap_a|对象，键恰为全部段 id，值为本段末端同期分接电流 A，无负载显式填 0|

## 规则与边界

每时段从末端逆推，段电流 I 为本段及下游分接电流之和。三相铜损 P = 3 × I² × R（W），
电量 E = P × hours / 1000（kWh）。按未舍入电量累加、排名。仅输出功率和电量时以
ROUND_HALF_UP 舍入至最多 6 位小数。分项显示值之和可能与总量略有差异。

|条件|处理|
|---|---|
|每相电阻 < 0 / = 0 / > 0|NEGATIVE_RESISTANCE，阻断全部计算 / 零损耗 / 正常计算|
|电流 < 0 / = 0 / > 0|输入无效 / 无本地负载 / 参与累加|
|时长 ≤ 0 或终点超出窗口|输入无效|
|起点小于 / 等于 / 大于上一终点（初始为 0）|输入无效 / 连续 / MISSING_INTERVAL|
|末尾未覆盖或 intervals 为空|MISSING_INTERVAL，缺口不补零|
|全期电量并列最大|按段顺序全部列出，包括全零情形|

## JSON 输出

- title、disclaimer、policy 为标题、辅助工具声明、拟议参数标记字符串。
- alerts 为数组，每项含 level（CRITICAL）、code（见上表）、message（中文说明）。无冲突为空数组。
- expected_hours、observed_hours 为预期和已提供的时长。全部测量值与计算值均以无指数、无多余尾零的十进制字符串输出。
- intervals 为明细数组，每项含 id、start_h、hours、segments。内层 segments 按输入段顺序列出
  id、tap_a（本段分接 A）、current_a（段电流 A）、loss_w、loss_kwh。
- 顶层 segments 为汇总数组，每项含 id、resistance_ohm、observed_kwh（该段观测电量）。
- 顶层 observed_kwh 为观测小计，total_kwh 为全期合计，largest_segment_ids 为最大损耗段 id 数组。
  有缺口时仅算观测数据，全期合计为 null，最大段数组为空。负电阻或无时段时两项电量均为 null，
  明细、汇总与最大段数组均为空。

## Markdown 输出

分段汇总、时段明细、最大损耗段（含并列）及负电阻告警中的每个段或时段 id 均使用独立的行内代码格式，
使 `S1` 和 `_S1_` 等不同 id 在渲染后仍可区分。JSON 中的 id 和告警文本保持原文。

## 适用限制

仅适用三相平衡、同相、时段内有效值恒定、每相电阻固定的模型。未计入反送、相位差、不平衡、温升变化及其他损耗。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示和中文报告。
- `test_engine.py` 提供计算、校验与 CLI 回归测试。
