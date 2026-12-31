---
name: battery-roundtrip-boundary
display_name: "储能同荷电状态往返效率核算"
version: "1.0.0"
description: "Find the first return after charging, prorate uniform interval flows and separate unmatched energy."
description_zh: "从连续分段计量中识别充电后首次回归初始储能量的时刻，拆分尾段并计算往返效率。"
---
# 储能同荷电状态往返效率核算

适用于储能测试记录复核。仅供辅助核算，不构成最终审计结论。
效率下限均为 **拟议 / PENDING_POLICY_PARAM**，无默认下限。

## 使用示例

在仓库根目录运行，以下 JSON 可保存为 `sample.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

```json
{
  "initial_kwh": 50,
  "min_efficiency_pct": "80",
  "intervals": [
    {"id":"A","start":0,"end":60,"stored_kwh":90,"import_kwh":44,"export_kwh":0,"aux_kwh":1},
    {"id":"B","start":60,"end":120,"stored_kwh":30,"import_kwh":0,"export_kwh":57,"aux_kwh":"1.5"}
  ]
}
```

示例在 B 的第 2/3 处（第 100 分钟）闭环。输入 46 kWh，交付 38 kWh，
效率 82.608696%，尾段交付 19 kWh、辅耗 0.5 kWh，仅警告，严格模式返回 0。
内置演示将下限改为 90%，严格模式返回 2。

`--demo` 与 `--input 路径` 必选其一。`--format` 可选 json 或 md（默认）。
正常及仅警告返回 0。添加 `--strict-exit` 后任一 CRITICAL 返回 2，否则有效报告返回 0。
参数或输入错误返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

## 输入约定

UTF-8 JSON 对象，可带 BOM。禁止重复键和额外字段。除下限外所有字段必填。
数值接受非负普通十进制数或对应字符串，整数部分 1 至 24 位，小数最多 12 位，
仅 ASCII 数字，允许负零。不接受布尔、指数、空白包裹、非有限数。

|字段|含义|
|---|---|
|initial_kwh|首段开始时的储能量|
|min_efficiency_pct|可选，0 至 100，拟议 / PENDING_POLICY_PARAM|
|intervals|按时间排列的 1 至 10000 个区间对象|
|id|区间唯一标识，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|start、end|相对分钟，起点小于终点，相邻区间首尾相接|
|stored_kwh|段末储能量，单位 kWh|
|import_kwh、export_kwh、aux_kwh|段内购入、交付、独立辅耗，单位 kWh。购入已含辅耗时独立辅耗填 0|

## 边界与判定

初值为 S，段初和段末为 A、B。从首段起累计，充电以储能量升至 S 以上为准。

|条件|处理|
|---|---|
|A ≤ S 或 B > S|继续寻找，初始持平或从下方回升到 S 不闭环|
|A > S 且 B = S|计入整段，停止寻找|
|A > S 且 B < S|计入 (A−S)/(A−B)，其余部分和后续全部区间归尾段|
|始终未回归|OPEN_CYCLE，整批归尾段|
|闭环输入为零（未闭环时检查整批）|ZERO_INPUT|
|闭环输入为正且交付超过输入|ENERGY_CONFLICT，保留计算值供复核|
|未舍入效率低于下限|BELOW_MINIMUM，等于或高于下限不触发此项|
|闭环后存在非零尾段流量|UNMATCHED_TAIL，仅 WARNING|

其余告警均为 CRITICAL。效率百分数 = 闭环交付 × 100 / (闭环购入 + 闭环独立辅耗)。
假定段内储能量线性变化、各流量均匀。无法识别段内多次穿越、验证仪表或推断设备容量。

## JSON 输出

结果为对象。数值均为普通十进制字符串，去尾零。ROUND_HALF_UP 仅用于输出，
初值、下限、比例和时刻最多 12 位小数，其余最多 6 位。独立舍入可能产生末位差异。

|字段|类型与含义|
|---|---|
|policy、disclaimer|字符串，拟议标识及辅助工具声明|
|initial_kwh、min_efficiency_pct|初值和下限，未设下限为 null|
|boundary|首个回归区间对象，含 id、计入比例 fraction、回归分钟 time，未闭环为 null|
|matched、tail|闭环、未匹配电量对象，各含 import_kwh、export_kwh、aux_kwh|
|input_kwh|闭环购入加独立辅耗，未闭环为零|
|efficiency_pct|效率百分数，未闭环或零输入为 null|
|alerts|数组，每项含字符串 level、code、message，无告警为空数组|

## 资源索引

- `engine.py` 离线命令行引擎，Python 3.10+ 标准库。
- `test_engine.py` 边界、输入、示例和命令行回归测试。
