---
name: milk-run-time-windows
display_name: "循环取货路径与时间窗优化"
version: "1.0.0"
description: "Find the earliest feasible depot return for up to nine pickups with directed travel times."
description_zh: "枚举单车循环取货顺序，核验容量和服务开始时间窗，输出最早回仓方案或无解原因。"
---
# 循环取货路径与时间窗优化

适用于单仓单车、固定行程时间的取货排程和方案复核。全部容量、时间窗及调度参数均为**拟议 / PENDING_POLICY_PARAM**。仅作调度辅助工具，不构成最终审计结论或发车指令。

## 使用示例

在技能目录运行，要求 Python 3.10+，仅依赖标准库。必选 `--demo` 或 `--input PATH` 之一，`--format` 可选 json（默认）或 md，`--strict-exit` 可选。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input plan.json --format json --strict-exit
python -X utf8 engine.py --input plan.json --format md
```

内置演示中首站均可按时开始，第二站均超窗，返回 TIME_WINDOW。以下内容可保存为 UTF-8 文件 plan.json。

```json
{
  "depot_start": 480,
  "capacity": "12.00",
  "pickups": [
    {"id":"A","open":490,"close":500,"load":5,"service":8},
    {"id":"B","open":485,"close":510,"load":7,"service":8}
  ],
  "travel_minutes": {
    "DEPOT":{"A":8,"B":10},
    "A":{"DEPOT":8,"B":12},
    "B":{"DEPOT":10,"A":12}
  }
}
```

示例结果为 optimal，顺序 A → B。A 在 488 到达，等待 2 分钟，498 离开。B 在 510 开始，518 离开，528 回仓，总载荷 12。反向访问时 A 超窗。

## 输入约定

所有字段必填，拒绝多余字段及重复键。数值可用 JSON 数字或普通十进制字符串，整数部分必填，整数、小数部分各至多 30 位 ASCII 数字。仅允许非负值，负零归零。拒绝布尔值、指数、非有限值、加号和空白。时刻均为同一起点起算的分钟数，跨日需连续累加。

|字段|类型和含义|
|---|---|
|depot_start|数值，仓库出发时刻|
|capacity|正数，车辆容量，与 load 单位一致|
|pickups|数组，1 至 9 项，每项为下述五字段对象|
|id|唯一非空字符串，区分大小写，保留 DEPOT 给仓库。禁止首尾空白、C0、DEL、C1、行分隔符、段分隔符及孤立代理码位|
|open、close|数值，最早和最晚服务开始时刻|
|load、service|数值，取货量和服务分钟数，允许为零|
|travel_minutes|对象，起点 ID 映射到终点 ID 与行驶分钟数的对象。包含 DEPOT 和全部站点，必须给出所有异点有向弧，禁止自环，允许非对称和零耗时|

## 规则与边界

空车出仓，每站恰访一次，途中不卸货。先校验全部输入，再检查总量。按 ID 顺序递归枚举，抵达时刻为上站离开时刻加行驶时间。开始时刻取抵达与开窗的较大值，离开时刻加上服务用时。末站离开后计入回仓行驶时间。采用 Decimal、70 位精度、ROUND_HALF_UP，输入范围内加减精确，比较前不舍入。

|比较项|小于|等于|大于|
|---|---|---|---|
|open 对 close|有效|单点窗|输入错误|
|总载荷对容量|继续|继续|全部超载|
|抵达对开窗|等待|立即开始|检查关窗|
|开始对关窗|可服务|可服务，允许关窗后离开|舍弃该前缀|
|回仓时刻对当前最优|替换|取 Unicode 码点字典序较小的 ID 序列|保留原方案|

## 输出与退出码

JSON 顶层对象固定如下。所有数值结果均为无指数、无小数尾零的十进制字符串。

|字段|含义|
|---|---|
|policy、disclaimer|字符串，拟议标记和辅助工具声明|
|depot_start、capacity、total_load|出发时刻、容量、总取货量|
|status、level|可行为 optimal、OK，无解为 infeasible、CRITICAL|
|reason|可行为 null。超载为 CAPACITY，容量足够但无可行顺序为 TIME_WINDOW|
|route|取货 ID 字符串数组，省略首尾仓库，无解为空数组|
|return_time|最早回仓时刻，无解为 null|
|schedule|逐站对象数组，无解为空数组。每项含 id、arrival（到达）、open、close、wait（等待）、start（开始）、departure（离开）、cumulative_load（取货后累计载荷）|

Markdown 输出中文摘要与逐站表或无解原因。有效输入默认退出 0，开启严格模式后 CRITICAL 退出 2。参数或输入无效时向标准错误输出提示并退出 1。模型不涵盖多车、分批、动态路况或回仓截止时间。

## 资源索引

- `engine.py` 提供命令行、校验、枚举与报告。
- `test_engine.py` 包含边界、异常、示例和命令行测试。
