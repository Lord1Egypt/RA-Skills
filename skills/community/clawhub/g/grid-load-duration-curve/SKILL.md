---
name: grid-load-duration-curve
display_name: "电网负荷持续曲线容量分解"
version: "1.0.0"
description: "Sort interval loads and integrate energy and utilization by capacity tranche."
description_zh: "按负荷降序生成持续曲线，计算各容量段电量、利用率及未覆盖电量。"
---
# 电网负荷持续曲线容量分解

适用于负荷持续曲线整理、分段容量利用分析和上限缺口复核。
容量上限及告警规则均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不作为最终审计结论或调度依据。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0。加 `--strict-exit` 时，出现 CRITICAL 退出 2，否则退出 0。
参数、文件或数据错误退出 1，错误信息写入标准错误。演示包含 48 MWh 未覆盖电量。

将下列 UTF-8 JSON 保存为 `sample.json`。

```json
{
  "intervals": [
    {"id": "低", "load_mw": 20, "duration_h": "1.5"},
    {"id": "高", "load_mw": "60", "duration_h": 0.5}
  ],
  "breakpoints_mw": [40, 60]
}
```

示例累计时长依次为 0.5、2 h，总电量 60 MWh。两段电量分别为 50、10 MWh，
利用率分别为 62.5%、25%，未覆盖电量为 0，严格模式退出 0。

## 输入约定

对象字段均必填，禁止多余字段及重复键。顶层仅含两个非空数组。

- `intervals` 每项为对象。`id` 是唯一、区分大小写的 1 至 64 字符串，
  仅允许 ASCII 字母、数字、下划线、短横线及 U+4E00 至 U+9FFF 汉字。
  `load_mw` 为非负负荷，`duration_h` 为正时长。
- `breakpoints_mw` 按顺序提供各段上限，首段下限隐含为 0，禁止再传起点 0。

数值可用普通 JSON 数字或十进制字符串。整数部分 1 至 30 位，可带 1 至 12 位小数。
负零按 0 处理。禁止空白、加号、科学计数法、布尔值、非有限值和控制字符。

## 规则与边界

负荷降序排列，同负荷保持输入顺序。累计时长包含当前时段。
对下限 L、上限 U、负荷 P、时长 h，分段电量为各时段
`min(max(P-L,0),U-L) × h` 之和。利用率为分段电量除以
`(U-L) × 总时长` 后乘 100。总电量为 Σ(P × h)，等于分段电量之和加未覆盖电量。

|条件|结果|
|---|---|
|时长或段宽 ≤ 0|拒绝输入|
|P ≤ L|本段贡献 0|
|L < P < U|本段贡献 (P-L) × h|
|P ≥ U|本段贡献 (U-L) × h|
|P ≤ 末段上限|该时段无未覆盖电量|
|P > 末段上限|超出部分乘时长计入未覆盖电量，触发 CRITICAL|

## JSON 输出

顶层对象字段如下。所有量值均为普通十进制字符串，省略无效尾零。
时长、功率及电量精确输出，仅利用率按 ROUND_HALF_UP 保留至多两位小数。

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议标记及辅助声明|
|total_h、total_energy_mwh、uncovered_energy_mwh|总时长、总电量、未覆盖电量|
|curve|对象数组，每项含 id、load_mw、duration_h、cumulative_h（累计小时）|
|tranches|对象数组，每项含 lower_mw、upper_mw、width_mw、energy_mwh、utilization_pct（百分数）|
|alerts|空数组或单个告警对象组成的数组，含 level（CRITICAL）、code（UNCOVERED_ENERGY）、message（中文说明）|

假设各时段负荷恒定、互不重叠。输入不含时间戳，无法核实漏报或重叠，也不推断实际停电或供电可靠性。

## 资源索引

- `engine.py` 提供计算、演示与双格式报告。
- `test_engine.py` 提供边界、异常及命令行回归测试。
