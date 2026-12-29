---
name: metro-headway-platform-safe
display_name: "轨道交通/地铁行车间隔（Headway）、断面满载率与站台候车人群密度安全核算器"
version: "1.0.0"
description: "Check directional capacity, section load, platform crowding, fleet and traction demand."
description_zh: "辅助复核高峰行车间隔、断面运能、站台积聚、车组和牵引供电余量。"
---
# 高峰运行图辅助复核

适用于单方向、等间隔、同编组方案比选。仅供运营工程辅助核算，不构成信号安全认证或最终审计结论。
全部阈值（含用户提供的最小时间和供电上限）均为**拟议 / PENDING_POLICY_PARAM**，应按项目核定。

## 使用示例

在技能目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一，路径为 `-` 时读标准输入。输入为 UTF-8，可带 BOM。
`--format json|md` 默认 md。参数或输入错误返回 1。有效报告默认返回 0，
加 `--strict-exit` 后仅 CRITICAL 返回 2。演示包含 WARN 和 CRITICAL。
Markdown 的站台表和风险提示均用行内代码原样显示站台代号（如 `A-B` 和 `A-_B_`），线路级提示显示“线路”。

```json
{
  "headway_sec": 120,
  "min_headway_sec": 110,
  "layover_sec": 180,
  "min_layover_sec": 150,
  "round_trip_sec": 5400,
  "train_rated_pax": 1200,
  "section_pax_h": 36000,
  "spare_pct": 10,
  "available_sets": 50,
  "simultaneous_sets": 5,
  "train_peak_kw": 3200,
  "supply_limit_kw": 18000,
  "limits": {
    "load_critical_pct": 120,
    "load_extreme_pct": 140,
    "density_critical": 2,
    "density_extreme": 3
  },
  "platforms": [
    {"id":"P1","area_m2":300,"alighting_pax":200,"arrivals_pax_h":12000,"left_behind_pax":0}
  ]
}
```

示例为 OK，运能 36000 人/小时，满载率 100%，积聚 600 人，密度 2 人/㎡，需 50 列，峰值 16000 kW。

## JSON 输入

除 limits 及其子项外均必填。拒绝重复键、未知字段和布尔数值。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括转义后解码得到的控制字符。
数值接受普通十进制 JSON 数或数字字符串，整数部分最多 9 位，小数最多 6 位，无指数、空格及正号。
负零归零。人数和列数须为整数。除明确允许零的字段外均为正数。

|字段|含义|
|---|---|
|headway_sec、min_headway_sec|计划间隔、信号最小间隔（秒）|
|layover_sec、min_layover_sec|受检折返停留（可零）、最小停留（秒）|
|round_trip_sec|含折返的全周转秒数，须大于受检停留|
|train_rated_pax、section_pax_h|单列额定人数、单向最大断面人次/小时（可零）|
|spare_pct、available_sets|备用百分数 0 至 100、可用总列数（含备用，可零）|
|simultaneous_sets、train_peak_kw、supply_limit_kw|同一供电范围同时牵引列数（不超过计划上线数）、单列峰值及供电上限（kW）|
|platforms|1 至 1000 个独立站台对象|
|platforms[].id|唯一脱敏代号，匹配 `[A-Z][A-Z0-9_-]{0,31}`|
|platforms[].area_m2|有效净候车面积（㎡）|
|platforms[].alighting_pax、arrivals_pax_h、left_behind_pax|本列下车人数、每小时新增候车人数、上轮滞留人数，均可零|
|limits|可部分覆盖示例中的四个默认值。100 < load_critical_pct < load_extreme_pct，0 < density_critical < density_extreme|

## 规则与边界

以 h 表示计划间隔。单向小时运能 = 3600 × 单列额定人数 / h，满载率 = 断面需求 × 100 / 运能。
间隔新增 = 每小时新增 × h / 3600。积聚 = 下车 + 间隔新增 + 滞留，密度 = 积聚 / 净面积。
上线列数 = 向上取整(全周转秒数 / h)，另加向上取整(上线列数 × 备用百分数 / 100)。
牵引峰值 = 同时牵引列数 × 单列峰值。

下表为拟议 / PENDING_POLICY_PARAM 默认分界。按未舍入值严格比较，等于分界不升级，同一指标仅报最高级。

|触发条件|代码与等级|
|---|---|
|满载率 >100%、>120%、>140%|LOAD_WARN（WARN）、LOAD_CRITICAL、LOAD_EXTREME|
|密度 >2、>3 人/㎡|DENSITY_CRITICAL、DENSITY_EXTREME|
|间隔、折返分别低于对应最低值|HEADWAY_SHORT、LAYOVER_SHORT|
|含备用需求 > 可用列数，峰值 > 供电上限|FLEET_SHORT、POWER_OVER|
|上轮滞留 >0|LEFT_BEHIND（WARN）|
|间隔新增 + 滞留 > 单列额定人数|CLEARANCE_OVER|

未标 WARN 的告警均为 CRITICAL。假设均匀到达、上下客短时重叠。
清空检查仅识别空车按额定容量仍不足的情形，未计车内留乘、通道疏散和局部拥挤。
牵引估算未模拟发车相位、电网潮流或再生制动。

## JSON 输出

- policy、disclaimer、status 分别为政策标记、免责声明和最高等级（OK、WARN、CRITICAL）。
- limits 为生效分界，inputs 为输入中除 platforms、limits 外的全部字段。
- capacity_pax_h、load_pct、active_sets、spare_sets、required_sets、traction_peak_kw
  依次为小时运能、满载百分数、上线列数、备用列数、总需求列数和牵引峰值。
- platforms 按原序保留全部站台字段，增加 waiting_pax（间隔新增）、accumulated_pax（积聚）、density_pax_m2（密度）。
- alerts 为告警数组，每项含 level、code、platform_id（线路级为 null）、message。无告警时为空数组。
- 所有数值输出为定点字符串，最多 6 位小数，ROUND_HALF_UP，去尾零。极小超限可能显示为分界值。

## 资源索引

- `engine.py` 提供命令行、脱敏演示与报告。
- `test_engine.py` 覆盖规则边界、输入、文档示例及退出码。
