---
name: rail-grade-consist-limit
display_name: "铁路坡道牵引与编组长度测算"
version: "1.0.0"
description: "Compute whole-car limits across segments and check a proposed consist."
description_zh: "按净牵引力和可用尾部长测算全线最大辆数，列出限制区段及再加一辆的超限量。"
---
# 铁路坡道牵引与编组长度测算

适用于同型、同载重车辆的方案比选。全部输入限值均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，不构成最终审核或行车许可。输入应已扣除机车占长并计入所需阻力，
本工具不推导坡度阻力，也不校核制动、黏着、车钩或动态工况。

## 使用示例

在技能目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必须二选一，路径为 `-` 时从标准输入读取。
`--format` 可选 `md`（默认）或 `json`。`-h` / `--help` 显示帮助。
输入或参数错误返回 1，错误写入标准错误。成功默认返回 0。
启用 `--strict-exit` 后有 CRITICAL 返回 2，否则返回 0。演示计划 51 辆，上限 50 辆。

以下为 case.json 的完整内容。

```json
{
  "net_drawbar_kn": "120.0",
  "car_tonnes": 80,
  "car_length_m": 15.5,
  "planned_cars": 50,
  "segments": [
    {"id": "坡段甲", "resistance_n_per_t": 30, "usable_length_m": 900},
    {"id": "站段乙", "resistance_n_per_t": 20, "usable_length_m": 780}
  ]
}
```

此例严格模式返回 0。最多 50 辆，增至 51 辆时坡段甲超力 2.4 kN，站段乙超长 10.5 m。

## 输入约定

UTF-8 JSON 对象，允许 BOM。禁止重复键、多余字段和缺失必填字段。
数值可用 JSON 数字或十进制字符串（可选负号，整数及可选小数部分各 1 至 36 位 ASCII 数字）。
拒绝布尔值、空白、指数及非有限值。负零归零。

|字段|约束|
|---|---|
|net_drawbar_kn|全线可用净牵引力 kN，≥ 0|
|car_tonnes|单车总质量 t，> 0|
|car_length_m|单车占长 m，> 0|
|planned_cars|唯一可选项，计划辆数，正整数|
|segments|非空区段对象数组，以下三项每段必填|
|id|非空字符串，NFC 规范化后唯一，区分大小写。禁止首尾空白、控制字符、格式字符、代理码及行段分隔符|
|resistance_n_per_t|单位阻力 N/t，> 0|
|usable_length_m|可用尾部长度 m，≥ 0|

## 规则与边界

采用 Decimal、300 位精度、ROUND_HALF_UP，计算中不预先舍入。
单车阻力 R = 单车吨数 × 单位阻力 ÷ 1000（kN）。
每段分别对净牵引力 ÷ R、可用尾部长度 ÷ 单车占长向下取整，全线取所有上限的最小值 M。

|条件|结果|
|---|---|
|某项整车上限 = M|该项限制全线，保留全部并列项|
|某项整车上限 > M|该项不限制全线|
|M + 1 辆的需求 ≤ 可用量|对应超限量为 0|
|M + 1 辆的需求 > 可用量|超限量为需求减可用量，仅供参考|
|M = 0|CRITICAL，NO_CAR|
|计划 < M 或 = M，或未提供|不产生计划告警|
|计划 > M|CRITICAL，PLAN_EXCEEDED，可与 NO_CAR 同时出现|

## JSON 输出

- `policy`、`disclaimer` 为拟议标记和辅助工具声明字符串。
- `max_cars`、`next_cars` 为整数 M 和 M + 1。`planned_cars` 为计划整数，未提供时为 null。
- `binding_segments` 为限制区段 id 字符串数组，按输入顺序排列。
- `segments` 按输入顺序列出区段对象。每项包含规范化字符串 `id`、单车阻力 `per_car_kn`、
  整数上限 `force_limit` 和 `length_limit`、限制因素数组 `binding`（可含 `force`、`length`，可为空）、
  增至 M + 1 辆的超力 `next_excess_kn` 和超长 `next_excess_m`。阻力与超限量均为十进制字符串。
- `alerts` 为告警对象数组，无告警时为空。每项含字符串 `level`（CRITICAL）、`code` 和中文 `message`。

## 资源索引

- `engine.py` 提供命令行、内置演示和报告。
- `test_engine.py` 覆盖数值边界、输入校验、文档示例和命令行。
