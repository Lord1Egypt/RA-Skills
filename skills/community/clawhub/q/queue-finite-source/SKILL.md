---
name: queue-finite-source
display_name: "有限源维修排队停机测算"
version: "1.0.0"
description: "Estimate steady-state downtime, waiting machines and hourly savings from adding one technician."
description_zh: "按有限设备群计算平均等待与停机台数，比较增配一名维修员的小时净节省。"
---
# 有限源维修排队停机测算

适用于同型设备维修排班、停机预算和增员方案初筛。仅作稳态测算辅助工具，不构成最终审计结论或用工决定。
所有停机上限均为拟议 / PENDING_POLICY_PARAM，须由使用方核定。

## 使用示例

在仓库根目录运行。`--demo` 与 `--input` 必选其一，`--input -` 从标准输入读取。
`--format` 支持 `md`（默认）与 `json`。`-h` 或 `--help` 显示帮助。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input case.json --format json
```

`case.json` 内容如下。

```json
{"scenarios":[{"id":"A","N":2,"c":1,"f":"0.1","r":"0.1","loss_per_hour":100,"tech_per_hour":15,"down_limit":"1.2"}]}
```

本例平均等待 0.400000 台，平均停机 1.200000 台，等级 WARNING。
每小时损失 120.00 元，增员后平均停机 1.000000 台，每小时减少损失 20.00 元，净节省 5.00 元。

## 输入约定

UTF-8 JSON（允许 BOM）。根对象仅含 `scenarios` 数组，长度 1 至 20。每项必须且只能包含以下字段，禁止重复键。

|字段|含义与边界|
|---|---|
|id|区分大小写的唯一脱敏标识，1 至 40 位 ASCII 字母、数字、下划线或短横线|
|N, c|设备数、当前维修员数，整数且 1 ≤ c ≤ N ≤ 500|
|f, r|每台运行设备每小时故障率 ≥ 0，每名忙碌维修员每小时修复率 > 0|
|loss_per_hour, tech_per_hour|每台停机设备的小时损失、每名新增维修员的小时成本，元，均 ≥ 0|
|down_limit|拟议 / PENDING_POLICY_PARAM 平均停机台数上限，0 至 N，含两端，无默认值|

数值接受 JSON 数字或同格式十进制字符串，整数部分最多 18 位，小数部分最多 8 位。
禁止指数、前导多余零、空白、布尔值和非有限值。负零归零。计数允许全零小数部分。
方案数量、设备数及数字长度限制为计算容量限制。

## 规则与边界

假定故障和维修时间独立且服从指数分布，每人同时修一台，修复后立即投入运行，无备件等待。
状态 i 为停机台数，范围 0 到 N。`w[0]=1`，`w[i]=w[i-1]×(N-i+1)×f/(min(i,c)×r)`。
引擎将权重与累积和同乘截至当前状态的维修率连乘积，消去中间除法。
按 `p[i]=w[i]/Σw` 归一化，平均等待为 `Σmax(i-c,0)p[i]`，平均停机为 `Σi p[i]`，含正在维修的设备。
平均停机台数即每小时损失的设备小时数。按 c+1 重算，停机差乘单位损失再减一人小时成本得到净节省。
负值表示增员增加成本。模型不预测单次故障或短期峰值。

|当前平均停机与拟议上限比较|level|单方案启用 --strict-exit|
|---|---|---|
|低于|OK|0|
|等于|WARNING|0|
|超过|CRITICAL|2|

比较使用未舍入值。有效输入默认退出 0，启用 `--strict-exit` 时任一 CRITICAL 退出 2。
输入或参数无效时向标准错误输出错误并退出 1。

## JSON 输出

根对象含 `title`（标题）、`policy`（拟议 / PENDING_POLICY_PARAM）、`disclaimer`（辅助工具声明）和 `results`（按输入顺序排列）。
每项含以下字段。

- `id`、`N`、`c`、`down_limit`、`level` 分别为标识、整数设备数、整数维修员数、上限字符串和等级。
- `expected_waiting`、`expected_down` 表示平均等待、停机台数。`hourly_loss`、`tech_per_hour` 表示每小时停机损失、新增一人小时成本。
- `add_one` 在 c=N 时为 null，否则为对象，含 `expected_down`（增员后平均停机台数）、`avoided_loss`（每小时减少的损失）、`net_saving`（每小时净节省）。

期望台数和金额分别以 6 位和 2 位定点字符串输出，按 ROUND_HALF_UP 独立舍入。

## 资源索引

- `engine.py` 提供命令行、递推计算与报告。
- `test_engine.py` 包含边界、输入校验与命令行测试。
