---
name: aviation-duty-pairing
display_name: "机组航段衔接最少配对"
version: "1.0.0"
description: "Match UTC flight legs to minimize crew starts, then handoff cost."
description_zh: "根据 UTC 航段、站点最少周转时间与交接报价，计算最少起班数及对应最低交接成本。"
---
# 机组航段衔接最少配对

用于排班初筛与报价复核。周转时间和起班上限均为**拟议 / PENDING_POLICY_PARAM**。
仅作排班辅助，不构成最终审计或放行依据。不校验执勤时长、休息、资质、基地返回或实际机组可用性。

## 使用示例

Python 3.10+，从仓库根目录执行。将下例保存为 UTF-8 文件 `input.json`。

```json
{
  "stations": {
    "XAA": {"turn_minutes": 20, "handoff_cost": 0},
    "XBB": {"turn_minutes": 30, "handoff_cost": "8.50"}
  },
  "legs": [
    {"id":"A","origin":"XAA","destination":"XBB","departure_utc":"2030-01-01T23:00Z","arrival_utc":"2030-01-02T00:10Z"},
    {"id":"B","origin":"XBB","destination":"XAA","departure_utc":"2030-01-02T00:40Z","arrival_utc":"2030-01-02T02:00Z"}
  ],
  "handoff_costs": [{"from_id":"A","to_id":"B","cost":"6.125"}],
  "max_crew_starts": 1
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件得到 A → B，间隔 1800 秒，起班 1，成本 "6.13"，退出 0。
`--demo` 与 `--input <path.json>` 必须二选一。`--format json|md` 默认 md。
输入或参数错误退出 1。有效报告默认退出 0，加 `--strict-exit` 且出现 CRITICAL 时退出 2。
内置演示需起班 2，超过拟议上限 1。

## 输入字段

根对象及嵌套对象均禁止重复键、未知字段。数字可用 JSON 数值或同形字符串，
非负普通十进制，整数部分最多 30 位，小数最多 12 位。拒绝前导多余零、空白、正号、
指数、非有限值与布尔值。负零按零处理。整数允许全零小数部分。

- `stations` 为对象，键为 3 或 4 位大写英文字母站码。所有起降站均须配置。
  值含 `turn_minutes`（整数分钟）和 `handoff_cost`（该站每次衔接的默认成本，统一计价单位）。
- `legs` 为非空对象数组。每项含唯一 `id`（1–64 位，英文字母或数字开头，其后还可用下划线、短横线），
  `origin`、`destination`（起降站码），`departure_utc`、`arrival_utc`（UTC 字符串，
  YYYY-MM-DDTHH:MMZ 或 YYYY-MM-DDTHH:MM:SSZ）。
- 可选 `handoff_costs` 为数组，默认空。每项含 `from_id`、`to_id`、`cost`，
  覆盖该有向航段对的站点成本。重复或不可行的航段对报错。
- 可选 `max_crew_starts` 为整数。省略则不检查起班上限。

## 规则与边界

|条件|处理|
|---|---|
|到达不晚于本段出发|输入错误|
|异站或后段出发不晚于前段到达|不可连，即使周转为零|
|同站正间隔小于最少周转|不可连|
|同站正间隔等于或大于最少周转|可连|
|起班数小于或等于上限|无预警|
|起班数大于上限|CRITICAL，保留最优结果|

每段各有一个到达节点和出发节点。以单位容量建二分图，逐次按势函数和 Dijkstra
寻找最短增广路，直到不可增广。先最大化衔接数，再最小化原始成本之和。
同距离按源、到达、出发、汇的顺序及节点 ID 字典序出队，等距保留先发现的前驱。
时间严格递增确保无环。从无前驱航段逐一追踪后继，孤段也算一次起班。
候选边可能随航段数平方增长，适合小批量离线分析。

## JSON 输出

- `policy`、`disclaimer` 为拟议标记和辅助声明字符串。
- `leg_count`、`match_count`、`crew_starts` 为航段数、匹配数、两者之差（整数）。
  `max_crew_starts` 为整数或 null。
- `matches` 按前段 ID 排序，每项含字符串 `from_id`、`to_id`、`station`，
  整数 `gap_seconds`、`turn_minutes` 及成本字符串 `cost`。
- `total_handoff_cost` 为交接总成本字符串。各项及原始总和分别用 Decimal ROUND_HALF_UP
  保留两位，显示分项相加可能与总额有尾差。
- `rotations` 为按首段 ID 排序的二维 ID 数组，内层按执行顺序排列。
- `alerts` 为空数组或含一条对象，字段为 `level`（CRITICAL）、`code`（CREW_START_LIMIT）和 `message`（中文说明）。

## 资源索引

- `engine.py` 提供命令行、匹配算法与中文报告。
- `test_engine.py` 提供标准库 unittest 测试及示例回归。
