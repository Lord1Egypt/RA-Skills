---
name: grid-cable-i2r
display_name: "馈线分段铜损电费核算"
version: "1.0.0"
description: "Compute three-phase feeder losses and interval costs, checking resistance and time conflicts."
description_zh: "按线段和时段核算三相导体铜损、电量及电费，检查负电阻和时段重叠。"
---
# 馈线分段铜损电费核算

适用于分段计量复核、分时定价测算。仅作辅助核算，不作为最终审计或结算依据。
未确认的政策参数或阈值均标记为 **拟议 / PENDING_POLICY_PARAM**。无内置电价或损耗率限值。

## 使用示例

Python 3.10+，仅需标准库。在仓库根目录执行，以下输入示例对应已有文件 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 md。
正常或仅警告返回 0，严重冲突仅在指定 `--strict-exit` 时返回 2，否则返回 0。
演示含正常、重叠与负电阻数据。参数、文件或输入无效返回 1，错误写入 stderr。
`-h` 或 `--help` 显示帮助。

```json
{
  "segments": [{
    "segment_id": "S1",
    "r_ref_ohm": "0.05",
    "alpha_per_c": "0.004",
    "intervals": [
      {"interval_id": "A", "start_hour": 0, "hours": 2, "phase_a": [100, 80, 60], "delta_c": 25, "tariff": "0.8"},
      {"interval_id": "B", "start_hour": 2, "hours": 1, "phase_a": [100, 100, 100], "delta_c": 0, "tariff": "0.6"}
    ]
  }]
}
```

示例 A 为 1100 W、2.2 kWh、1.76 元，B 为 1500 W、1.5 kWh、0.9 元。
合计 3.7 kWh、2.66 元，预警为空。

## 输入约定

UTF-8 JSON（可带 BOM），对象字段如示例，全部必填，禁止多余或重复键。
segments 和 intervals 是非空对象数组。segment_id 全局唯一，interval_id 在段内唯一。
ID 为 1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字，区分大小写。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 24 位，可接小数点及 1 至 18 位小数；
只用 ASCII 数字，可带前置负号。拒绝布尔、空白、指数和非有限数。负零归零。

|字段|单位与含义|
|---|---|
|r_ref_ohm|参考温度下整段单相电阻 Ω，三相相同|
|alpha_per_c|非负相对温度系数，单位 1/℃|
|start_hour、hours|共同时间原点起算的非负小时数、正时长，均可含小数|
|phase_a|恰好三个非负相电流有效值，单位 A|
|delta_c|导体温度减参考温度，单位 ℃，允许正负|
|tariff|该时段非负单价，元/kWh|

## 规则与边界

每段每时段 R = r_ref_ohm × (1 + alpha_per_c × delta_c)，P = R × Σ I²，
E = P × hours / 1000，费用 = E × tariff。按未舍入值累加，再分别 ROUND_HALF_UP。
时段内参数视为恒定，跨电价变化点须拆分。忽略中性线、接头附加损耗和其他设备损耗。
线性温度模型适用范围及原始计量数据由使用方复核。

|条件|处理|
|---|---|
|参考或修正电阻 < 0|CRITICAL / NEGATIVE_RESISTANCE，保留修正值，功率、电量、费用为 null|
|两电阻均非负，修正值 = 0 或 > 0|分别按零损耗或公式核算|
|时长 ≤ 0 或同段起点倒序|输入无效|
|同段起点 < 之前最大终点|CRITICAL / OVERLAP，保留单行试算，指出一个冲突时段|
|起点 = 或 > 之前最大终点|首尾相接或有间隔，均合法，空档不补算|

采用左闭右开区间，不同段独立。任何严重冲突均暂停整单合计。

## JSON 输出

- title、policy、disclaimer 为标题、政策标记和辅助工具声明字符串。
- rows 按输入顺序列出 segment_id、interval_id、start_hour、end_hour（起点加时长）、
  hours、tariff、r_ohm（修正电阻）、power_w、energy_kwh、cost_yuan。
- totals 为含 energy_kwh、cost_yuan 的对象，严重冲突时为 null。
- alerts 为数组，每项含 segment_id、interval_id、level（CRITICAL）、code（见上表）、message（中文说明）。
- 非空数值均输出普通十进制字符串，去除小数尾零。W、kWh 最多六位小数，元最多两位小数，
  其他量原精度。合计可能与显示明细相加略有差异。Markdown 用破折号表示缺失数值。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示及两种报告。
- `test_engine.py` 覆盖公式、边界、输入、示例与退出码。
