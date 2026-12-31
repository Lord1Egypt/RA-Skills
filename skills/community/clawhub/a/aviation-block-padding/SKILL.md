---
name: aviation-block-padding
display_name: "航班轮转延误吸收核算"
version: "1.0.0"
description: "Propagate UTC aircraft rotations and reconcile flight and ground delay changes."
description_zh: "按计划时刻、实际轮挡分钟和最低过站时间，核对单机轮转的延误新增与吸收。"
---
# 航班轮转延误吸收核算

用于单机连续航段复盘或情景推演。仅供辅助核算，不构成最终审计结论或运行放行依据。
最低过站时间及末段红线（含默认值与传入值）均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+ 标准库运行。将下方 JSON 保存为 input.json。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "initial_delay": "12.5",
  "critical_delay": 30,
  "legs": [
    {"id":"L1","origin":"S1","destination":"S2","departure_utc":"2030-01-01T08:00Z","arrival_utc":"2030-01-01T09:00Z","actual_block":55,"min_turn":0},
    {"id":"L2","origin":"S2","destination":"S3","departure_utc":"2030-01-01T09:35Z","arrival_utc":"2030-01-01T10:35Z","actual_block":60,"min_turn":30}
  ]
}
```

示例中飞行吸收 5 分钟，地面吸收 5 分钟，末段延误 2.5 分钟，WARNING，退出 0。
内置演示末段延误 30 分钟，CRITICAL，严格模式退出 2。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`（默认 md）、
`--strict-exit`（仅 CRITICAL 返回 2）。有效输入其余情况返回 0。参数或输入错误写入 stderr 并返回 1。
`-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8 对象，可带 BOM。拒绝重复键、多余字段和缺失必填项。分钟可用 JSON 数字或普通十进制字符串，
整数最多 24 位，小数最多 6 位，无多余前导零、正号、空白、指数、布尔或非有限值。负零归零。

|字段|规则|
|---|---|
|initial_delay|首段出发延误，非负|
|critical_delay|可选，正数，默认 30 分钟|
|legs|非空数组，按轮转顺序，每项含下列全部字段|
|id|航段唯一标识|
|origin、destination|起止站，后段起站须等于前段终站|
|departure_utc、arrival_utc|计划出发、到达，格式 YYYY-MM-DDTHH:MMZ 或 YYYY-MM-DDTHH:MM:00Z|
|actual_block|实际轮挡分钟，正数|
|min_turn|本段出发前最低过站分钟，非负，首段固定为 0|

航段与站点标识区分大小写，1 至 40 位，首位为 ASCII 字母或数字，其余还可用下划线、短横线。

## 核算与边界

首段按计划加初始延误出发。后段取计划出发与前段实际到达加本段最低过站两者中的较晚者。
实际到达等于推算出发加实际轮挡。延误取实际减计划与零的较大值。提前到达可用于下一次过站。

|比较对象|小于|等于|大于|
|---|---|---|---|
|计划到达相对本段计划出发|拒绝|拒绝|有效|
|本段计划出发相对前段计划到达|拒绝|允许|允许|
|本段出发延误相对前段到达延误|地面吸收|无变化|地面新增|
|本段到达延误相对本段出发延误|飞行吸收|无变化|飞行新增|
|末段延误相对红线|零为 OK，正数为 WARNING|CRITICAL|CRITICAL|

首段地面变动为零。变动量取差的绝对值。对账差非零也触发 CRITICAL。
不模拟额外等待、机组限制、换机或取消。站点仅按输入标识衔接，不验证实际航线或记录真实性。

## JSON 输出

成功返回对象。所有分钟为十进制字符串，去除无意义尾零。仅逐段延误、偏差和变动量按 ROUND_HALF_UP
保留最多两位小数，逐行显示值相加可能有尾差。汇总、判断及对账均用未舍入值。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助工具声明|
|status|OK、WARNING 或 CRITICAL|
|initial_delay、critical_delay|初始延误、生效红线|
|legs|数组，每项保留输入七字段，增加下述明细|
|scheduled_block|计划轮挡分钟|
|departure_delay、arrival_delay|出发、到达延误|
|arrival_offset|实际到达相对计划的有符号分钟，负值为提前|
|flight_gained、flight_absorbed、ground_gained、ground_absorbed|每段飞行新增、飞行吸收、地面新增、地面吸收|
|totals|对象，键为上述四个变动字段，值为各自合计|
|final_delay|末段到达延误|
|reconciled_delay|初始延误加两类新增合计，再减两类吸收合计|
|difference|final_delay 减 reconciled_delay|

## 资源索引

- `engine.py` 提供命令行、核算及中文报告。
- `test_engine.py` 提供边界、输入校验、示例和 CLI 回归测试。
