---
name: energy-heat-rate-commit
display_name: "机组启停最小运行成本"
version: "1.0.0"
description: "Optimize hourly unit commitment with quadratic costs and minimum up and down times."
description_zh: "按逐小时最低出力需求求单机最低启停及运行成本，定位首个不可行小时。"
---
# 机组启停最小运行成本

适用于报价试算、启停方案比选、逐小时需求可行性复核。所有运行限值与费用均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不构成调度指令或最终审计结论。

## 使用示例

在仓库根目录使用 Python 3.10+，将下方 JSON 保存为 UTF-8 文件 `plan.json`。

```bash
python -X utf8 scripts/engine.py --input plan.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
输入或参数错误返回 1。有效报告默认返回 0，加 `--strict-exit` 后 CRITICAL 返回 2，可行仍返回 0。
演示在第 5 小时超出上限。

```json
{
  "min_output": 10, "max_output": 50,
  "startup_fee": 100, "idle_cost": 5,
  "a": "0.01", "b": 2, "c": 1,
  "min_on_hours": 2, "min_off_hours": 1,
  "initial_state": "off", "initial_age": 1,
  "hours": [
    {"hour": 1, "required_output": 20},
    {"hour": 2, "required_output": 0},
    {"hour": 3, "required_output": 30}
  ]
}
```

示例连续开机三小时，出力依次为 20、10、30 MW，累计成本依次为 150.00、177.00、252.00 元。

## 输入约定

根对象和小时对象字段均必填，禁止多余键和重复键。数值为非负普通十进制 JSON 数字或字符串，
整数部分 1 至 24 位，小数部分如有则 1 至 12 位，仅接受 ASCII 数字，可带负号表示零。
禁止布尔值、指数、非有限数、空白及控制字符。整数允许零小数尾数。

|字段|含义|
|---|---|
|min_output, max_output|开机出力上下界（MW），前者不得大于后者|
|startup_fee, idle_cost|每次启动费（元）、每开机小时空载费（元）|
|a, b, c|小时燃料费用二次项、一次项、常数项系数，按 MW 折算为元|
|min_on_hours, min_off_hours|最短连续开机、停机小时数，整数，可为零|
|initial_state, initial_age|期初状态字符串 on 或 off，及该状态已完成的整数小时数|
|hours|非空数组，每项含从 1 连续递增的整数标识 hour 和最低需求 required_output（MW）|

## 规则与边界

|条件|处理|
|---|---|
|需求为零|可停机或按最小出力开机，仍须满足切换限制|
|需求大于零且低于下限|开机按下限运行，允许富余出力|
|需求在上下限内（含两端）|开机出力等于需求|
|需求超过上限|该小时不可行|
|前一状态已持续时长小于最短时长|只能延续原状态|
|时长等于或大于最短时长|可切换，切换当小时末时长为 1|

停机费用为零。开机每小时运行费为 idle_cost + a × P² + b × P + c，P 为实际出力。
仅 off 转 on 加收 startup_fee。非负系数保证最低可行出力最省。
逐小时按状态和已持续时长保留最低累计费用，达到最短时长的同状态记录可合并。
同价按完整序列首个不同小时优先 off。按未舍入金额比较和累计，展示时各自 ROUND_HALF_UP 到分。
期末不强制完成剩余最短时长。未模拟多机、爬坡、弃电费用或跨期成本。

## 输出约定

JSON 根对象含以下字段，Markdown 展示同一测算结果。

- `title`、`policy`、`disclaimer` 为标题、拟议标识、辅助声明字符串。
- `feasible` 为布尔值。`first_infeasible_hour` 为首个不可行小时整数，可行时为 null。
- `total_cost` 为全期最低费用，不可行时为 null。费用均为两位小数字符串（元）。
- `path` 为全期或首个不可行小时前的最优路径数组，可为空。每项含整数 `hour`、`age`（小时末真实连续时长），
  字符串 `state`（off/on）、`required_output`、`output`（需求与实际出力，十进制字符串），
  费用 `startup_cost`、`operating_cost`、`cumulative_cost`（本小时启动、运行及截至该小时累计）。
- `alerts` 可行时为空数组，否则含一个对象，字符串字段为 `level`（CRITICAL）、`code`（INFEASIBLE）、`message`（小时、需求和原因）。

## 资源索引

- `engine.py` 提供离线命令行引擎。
- `test_engine.py` 提供边界、穷举对照和命令行测试。
