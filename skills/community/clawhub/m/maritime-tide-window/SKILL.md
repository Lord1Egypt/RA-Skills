---
name: maritime-tide-window
display_name: "船舶潮窗连续通航测算"
version: "1.0.0"
description: "Interpolate tide knots and check continuous transit and departure windows."
description_zh: "根据相对分钟潮位序列测算最低潮位、连续潮窗与可出发区间，核对拟出发时刻。"
---
# 船舶潮窗连续通航测算

适用于潮位表初筛、通航时长复核与计划冲突检查。全部限值均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不构成最终审核或通航许可。输入应使用统一高程基准和时间原点。
仅在给定区间内作线性插值，不外推，不模拟气象、流速、沿途水深变化或观测误差。

## 使用示例

从仓库根目录执行。--demo 与 --input 必选其一，--format 可选 json（默认）或 md，--help 查看帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input tide.json --format json --strict-exit
```

演示拟在第 91 分钟出发，超过最晚时刻，严格模式返回 2。下例为 tide.json，恰好在最晚时刻出发，返回 0。

```json
{
  "chart_depth_m": "8.5",
  "draft_m": 9,
  "squat_m": "0.3",
  "clearance_floor_m": "0.7",
  "transit_minutes": 60,
  "departure_min": 90,
  "knots": [
    {"id": "A", "minute": 0, "height_m": 1},
    {"id": "B", "minute": 90, "height_m": 2.5},
    {"id": "C", "minute": 180, "height_m": 1}
  ]
}
```

最低潮位为 1.5 米，潮窗为 [30, 150]，出发区间为 [30, 90] 分钟。

## JSON 输入

UTF-8 对象，允许 BOM。仅 departure_min 可省略，禁止重复键和额外字段。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 24 位，可附 1 至 12 位小数。
仅允许 ASCII 数字、小数点和前置负号。拒绝空白、布尔、指数及非有限数，负零按零处理。

|字段|含义与限制|
|---|---|
|chart_depth_m|海图水深，非负米数|
|draft_m|吃水，正米数|
|squat_m|航行下沉量，非负米数|
|clearance_floor_m|拟议最低富余水深，非负米数|
|transit_minutes|连续通航时长，非负分钟|
|departure_min|可选拟出发时刻，非负相对分钟|
|knots|至少两个对象，均且仅含下列三个字段|
|knots[].id|唯一且区分大小写，1 至 64 个英文字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|knots[].minute|非负相对分钟，严格递增|
|knots[].height_m|潮位米数，可负|

## 判定边界

最低潮位 = 吃水 + 航行下沉量 + 最低富余水深 − 海图水深，允许结果为负。
潮位跨越门槛时，交点为左时刻加上时间跨度乘以门槛与左潮位之差再除以右左潮位差。
水平段直接比较。合并相接的达标闭区间后逐窗扣减时长，不累计跨窗时间。

|条件|结果|
|---|---|
|潮位低于门槛|中断|
|潮位等于或高于门槛|达标，保留孤立等值点|
|窗长小于时长|该窗无出发时刻|
|窗长等于时长|仅起点可出发|
|窗长大于时长|从起点到终点减时长，含两端|
|时长为零|WARNING / ZERO_DURATION，仅检查瞬时达标|
|无可出发区间|CRITICAL / NO_WINDOW|
|存在可出发区间但计划不在其中，包括超出观测范围|CRITICAL / PLAN_CONFLICT|

## JSON 输出

- policy、disclaimer 为限值标识与辅助声明字符串。
- minimum_tide_m、transit_minutes 为最低潮位和时长。departure_min、departure_feasible 为拟出发时刻和可行布尔值，未指定计划时两者均为 null。
- windows 为按时间排列的连续达标窗数组。每项含 start_min、end_min、earliest_min、latest_min。后两项为最早和最晚出发时刻，时长不足时均为 null。无达标点时数组为空。
- alerts 为告警数组，每项含 level、code、message 三个字符串，无告警时为空。
- 所有非空数值输出为普通十进制字符串，去掉小数尾零。Decimal 按 ROUND_HALF_UP 显示至多 12 位小数，判断使用精确交叉乘积。显示相同的边界可能有微小差异，复核具体时刻请传入 departure_min。

输入或参数无效返回 1。有效输入默认返回 0，启用 --strict-exit 后有 CRITICAL 返回 2，仅警告或无告警返回 0。

## 资源索引

- engine.py 提供计算与命令行报告。
- test_engine.py 提供边界、校验及命令行回归测试。
