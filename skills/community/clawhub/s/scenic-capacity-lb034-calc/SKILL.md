---
name: scenic-capacity-lb034-calc
display_name: "文旅景区空间承载量（LB/T 034）、有效可游面积剥离与五大公共设施短板核算器"
version: "1.0.0"
description: "Estimate scenic area capacity, identify facility bottlenecks and flag current and peak crowd loads."
description_zh: "按分区扣除不可游面积，核算瞬时与日空间容量，定位五类设施短板并提示客流风险。"
---
## 用途与限制

适用于景区方案比选、节假日客流预演和现场计数复核。仅作辅助测算，不构成最终审计或核定限流依据。
LB/T 034 仅标识空间承载量测算场景。本工具未核验标准版本、适用条款或项目批复。
人均面积、周转、设施折算及预警阈值均为**拟议 / PENDING_POLICY_PARAM**，须结合现场数据与核定方案复核。
不推断生态、安全疏散或局部分流上限，不自动执行限流。

## 命令行

在仓库根目录使用 Python 3.10+。将下方示例保存为当前工作目录的 `sample.json` 即可运行输入示例。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
正常输出到标准输出，默认退出 0。加 `--strict-exit` 时 CRITICAL 退出 2，OK 与 WARN 退出 0。
参数或输入无效一律退出 1，错误写入标准错误。

## 输入示例与约束

```json
{
  "zones": [
    {"id":"A","gross_area":6000,"water":500,"restricted":200,"green":200,"admin":100,"per_capita_area":10},
    {"id":"B","gross_area":3600,"water":0,"restricted":300,"green":300,"admin":0,"per_capita_area":6}
  ],
  "daily_turnover":2.5,
  "facilities":{
    "parking":{"units":300,"visitors_per_unit":3},
    "visitor_center":{"units":10,"visitors_per_unit":100},
    "restrooms":{"units":40,"visitors_per_unit":20},
    "dining":{"units":250,"visitors_per_unit":4},
    "shuttle":{"units":20,"visitors_per_unit":45}
  },
  "current":640,
  "peak":820
}
```

UTF-8 JSON 对象，允许 BOM。示例各层字段全部必填，拒绝重复键和额外字段。
数值用 JSON 数字或同形字符串，除下列要求严格大于 0 的字段外均可为 0。整数部分 1 至 10 位，无多余前导零，小数部分可省略或为 1 至 4 位。
只用半角数字，不接受指数、布尔、空白字符、非有限数或正号。负零按 0 处理，其他负数无效。
计数字段 `units`、`current`、`peak` 按数值判断是否为整数。小数部分全为零时允许输入，如 `640.0`、`"40.0000"`，分别输出 `"640"`、`"40"`。非零小数或超过四位小数均无效。

- `zones` 为 1 至 64 个互不重叠的分区。唯一字符串 `id` 匹配 `[A-Z][A-Z0-9_-]{0,31}`。
  `gross_area` 为正平方米数，`water/restricted/green/admin` 分别为水域、禁入、绿地、管理面积，须预先去重且合计不超过分区总面积。`per_capita_area` 为正平方米/人。
- `daily_turnover` 为正日周转次数。`current` 与 `peak` 为同一统计期实时与峰值在园人数，均为非负整数，峰值含当前时点且不得更小。
- `facilities` 含停车位 parking、游客中心 visitor_center、卫生间 restrooms、餐位 dining、接驳运力 shuttle。
  每项 `units` 为非负整数，依次可用车位、服务窗口、厕位、座位、车辆计数。
  五类设施的 `visitors_per_unit` 均为每单元折算的瞬时在园人数，必须为正数（> 0），最小可填 `0.0001`。设施无可用单元时填 `units = 0`，折算系数仍须为正。
  须按使用比例、服务效率等事先换算到相同瞬时口径，不能直接填日吞吐量。

## JSON 输出与规则

根对象各字段如下。所有数值输出为普通十进制字符串，负荷率在零容量时为 null。
空间容量、综合容量及负荷率用 ROUND_HALF_UP 保留四位小数，其余数值去掉无意义尾零。短板和预警均按未舍入值判定。
直接调用 `calculate(data)` 时，数值字段可传入符合上述十进制格式的字符串、整数或 Decimal。读取示例时可用 `json.loads(text, parse_float=str)` 保留小数原文。
计算使用独立的 Decimal 上下文，不继承或修改调用方的精度、舍入方式、指数范围和异常设置。

- `policy`、`disclaimer` 为拟议标识和免责声明，`warn_pct`、`critical_pct` 为固定百分数 80、100。
- `zones` 数组各项保留输入字段并增加 `non_tourable_area`（四项之和）、`effective_area`（总面积减剥离面积）、`c_inst`（有效面积除以人均面积）。
- 根级 `gross_area`、`non_tourable_area`、`effective_area`、`c_inst` 分别汇总各区对应值。`daily_turnover` 回显周转次数，`c_day` 为空间瞬时容量乘日周转次数，单位人次/日。
- `facilities` 同输入结构，每项增加 `capacity`，等于 units 乘 visitors_per_unit。`facility_min` 为五项最小值，`bottlenecks` 为所有达到该值的设施键数组。
- `effective_inst` 取 c_inst 与 facility_min 较小值。`binding` 为达到综合最小值的全部来源数组，空间用 space，设施用原键，顺序为空间优先、设施按示例顺序。
- `loads` 下 `current` 与 `peak` 各含 `visitors`（人数）、`load_pct`（人数 × 100 ÷ effective_inst）、`level`（下表）。根级 `level` 为两者最高级。

|条件|level|含义|
|---|---|---|
|正容量且负荷 < 80%|OK|正常|
|80% ≤ 负荷 < 100%|WARN|黄色预警|
|负荷 ≥ 100%|CRITICAL|红色限流预警|
|容量为零且无人|OK|无客流，负荷率未定义|
|容量为零且有人|CRITICAL|红色限流预警，负荷率未定义|

示例与演示均得有效面积 8000 平方米，空间瞬时 1000.0000 人、日容量 2500.0000 人次。
卫生间为唯一短板，综合瞬时容量 800.0000 人，实时 80.0000% 为 WARN，峰值 102.5000% 为 CRITICAL。
