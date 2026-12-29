---
name: solar-offgrid-power-sizer
display_name: "野外无电监测点太阳能离网功耗核算、蓄电池连阴雨续航与冬夏冗余校核器"
version: "1.0.0"
description: "Size an off-grid monitoring station battery and PV array against winter and summer daily energy budgets."
description_zh: "汇总交流与直流设备日耗，校核冬夏连阴雨续航、最差月发电和回充余量。"
---
# 野外无电监测点太阳能离网功耗核算、蓄电池连阴雨续航与冬夏冗余校核器

适用于水文、生态和物联网离网站点方案比选。所有项目参数与风险阈值均为**拟议 / PENDING_POLICY_PARAM**，须按现场资料核实。本工具仅供辅助核算，不构成最终审计或工程验收结论。

## 运行

在仓库根目录用 Python 3.10+ 运行，无需安装依赖。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input station.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。`-h` 或 `--help` 显示帮助。参数、输入或十进制运算异常均返回 1，错误写入标准错误。十进制异常单独提示「十进制计算或数值格式化失败」。有效报告写入标准输出，默认返回 0。指定 `--strict-exit` 时含 CRITICAL 返回 2，只有 WARNING 或无预警返回 0。以上三例依次返回 2、0、0。

## 输入示例 station.json

```json
{
  "voltage_v": 24,
  "rainy_days": 3,
  "battery_ah": 125,
  "dod": "0.8",
  "inverter_efficiency": 0.8,
  "panel_w": 300,
  "pv_efficiency": "0.8",
  "recovery_margin": "0.25",
  "winter": {"peak_sun_hours": 2.5, "capacity_factor": 0.75},
  "summer": {"peak_sun_hours": 5, "capacity_factor": 1},
  "devices": [
    {"id": "probe", "supply": "DC", "quantity": 2, "power_w": 5, "hours_per_day": 24},
    {"id": "camera", "supply": "AC", "quantity": 1, "power_w": 32, "hours_per_day": 6}
  ]
}
```

UTF-8 JSON 对象，可带 BOM。示例各层字段全部必填，拒绝重复键和额外字段。字段名和字符串值均不得含 C0、DEL 或 C1 控制字符，转义后解码得到的控制字符也会被拒绝。数值可用 JSON 数字或同格式字符串，普通十进制，整数部分最多 9 位且无多余前导零，小数最多 6 位，无空白、指数、布尔值或非有限值。上限默认 999999999，负零按零处理。

`voltage_v`、`rainy_days` 和设备 `quantity` 只接受无小数点的正整数或对应字符串。例如 `24` 和 `"24"` 可用作电压，`24.0` 和 `"24.0"` 均无效。

|位置与字段|含义及取值|
|---|---|
|根 voltage_v|电池组标称电压，12、24 或 48 V|
|根 rainy_days|无光伏输入的连续天数，正整数|
|根 battery_ah、panel_w|该电压下电池组标称 Ah、光伏阵列标称 W，均 ≥ 0，零表示未配置|
|根 dod、inverter_efficiency、pv_efficiency|允许放电深度、交流逆变效率、光伏到母线综合效率，均在 (0,1]|
|根 recovery_margin|额外回充量与母线日耗之比，≥ 0，0.25 表示多发 25%|
|根 winter、summer|各为一个对象，peak_sun_hours 为该季最差月日均峰值日照小时 (0,24]，capacity_factor 为该季温度下电池容量保留比例 (0,1]|
|根 devices|1 至 1000 个设备对象|
|设备 id、supply|脱敏标识匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，忽略大小写唯一，禁用 NaN、Inf、Infinity。供电类型严格为 DC 或 AC|
|设备 quantity、power_w、hours_per_day|台数为正整数，单台运行功率 W 为正，每日累计运行小时 (0,24]，连续运行填 24|

## 算法与输出

JSON 中所有数值均为普通十进制字符串。计算与输出量化均使用 100 位 Decimal 精度。JSON、Markdown 和直接调用 `render_markdown(calculate(data))` 均按 ROUND_HALF_UP 保留至多 18 位小数，去掉小数末尾的零，舍入至零时显示 `0`。输入上限不限制计算结果的大小。风险比较交叉相乘，避免循环小数舍入影响。选型时按两季各自最低需求的较大值向上留量，并复核预警。

- 根 `title`、`policy`、`disclaimer` 为标题、拟议标记、辅助工具声明字符串。`system` 回显上述根对象的八个数值字段。
- `devices` 按输入顺序回显五个字段，增加 `device_wh`（台数 × 功率 × 小时）与 `bus_wh`（直流原值，交流除以逆变效率）。JSON 保留原始设备标识，Markdown 表格用行内代码显示标识，防止下划线被解析为强调标记。
- 根 `daily_device_wh` 为设备日耗合计，`daily_bus_wh` 为母线日耗 L，按直流合计加交流合计除以逆变效率计算。`reserve_wh` 为 R = L × 连阴雨天数，`pv_target_wh` 为 T = L × (1 + 回充比例)。
- `seasons` 含 `winter` 和 `summer` 对象，各自回显 `peak_sun_hours` 和 `capacity_factor`，另含下表字段。令 F 为 dod × capacity_factor，H 为 peak_sun_hours × pv_efficiency。

|季节字段|计算|
|---|---|
|usable_wh、autonomy_days|电压 × 标称 Ah × F，所得可用 Wh 除以 L 得续航天数|
|min_battery_wh、min_battery_ah|R / F，所得最低标称 Wh 再除以电压|
|battery_surplus_wh|usable_wh − R|
|pv_daily_wh、min_panel_w|panel_w × H，T / H|
|pv_surplus_wh|pv_daily_wh − T|

`alerts` 为数组，依冬、夏及各季电池、光伏顺序排列，每项为字符串字段 `season`（winter 或 summer）、`code`（BATTERY 或 PV）、`level` 和中文 `message`。两项独立判断。

|储能或发电余量|level 与含义|
|---|---|
|< 0|CRITICAL，存在断电风险|
|= 0|WARNING，刚好满足目标|
|> 0|该项不产生预警，全部充足时数组为空|

示例设备日耗 432 Wh，母线日耗 480 Wh，储能目标 1440 Wh，光伏日目标 600 Wh。冬季最低 2400 Wh、100 Ah、300 W，只有光伏刚好达标。夏季两项均充足。

## 使用限制

两季共用同一负载表，假设起始满电、停机零耗电、直流直供。待机耗电可另列设备，按实际时段拆分。回充比例只约束单日额外发电量，无法保证指定天数内回满。未模拟逐时遮挡、启动浪涌、电池老化、控制器限流或电气保护。季节输入为独立工况，无时间序列或月份顺序假设。
