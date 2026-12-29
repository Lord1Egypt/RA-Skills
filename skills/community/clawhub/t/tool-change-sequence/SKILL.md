---
name: tool-change-sequence
display_name: "换模顺序最短停机测算"
version: "1.0.1"
description: "Check directed change times for conflicts and find a minimum open mold change path with lexical tie breaking."
description_zh: "根据起始模具、待换清单和有向时间求最短开放路径，提示时间冲突、缺失记录与规模超限。"
---
# 换模顺序最短停机测算

适用于单机排产前比较换模顺序、检查有向时间表。仅供排产辅助测算，不作为最终审核或现场操作指令。
不计生产工时、交期、并行作业、设备兼容性或回到起始模具的时间。

## 使用示例

在仓库根目录运行，以下 JSON 可保存为 UTF-8 的 `input.json`。

```json
{
  "initial_mold": "S",
  "required_molds": ["B", "A"],
  "changes": [
    {"from": "S", "to": "A", "minutes": 6},
    {"from": "S", "to": "B", "minutes": "7.5"},
    {"from": "A", "to": "B", "minutes": "4.125"},
    {"from": "B", "to": "A", "minutes": 3}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件返回路径 S → A → B，合计 "10.13" 分钟，无告警，退出 0。
演示缺少模丙 → 模甲，已知最短路径为原模 → 模甲 → 模乙 → 模丙，合计 "15.38" 分钟。上述两条演示命令分别退出 2 和 0。
`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
报告写入标准输出。有 CRITICAL（含时间冲突）且启用 `--strict-exit` 时退出 2，其余报告退出 0。输入或参数错误写入标准错误并退出 1，不生成报告。
`-h` 或 `--help` 查看帮助。

## 输入契约

所有字段必填，拒绝额外字段和重复 JSON 键。相同方向的多条记录按下表区分同值重复与异值冲突。

|字段|类型及约束|
|---|---|
|initial_mold|起始模具 ID|
|required_molds|非空 ID 数组，互异且不含起始模具|
|changes|有向记录数组，可为空。每项仅含 from、to、minutes|
|from / to|来源为起始或待换模具，目标为不同的待换模具|
|minutes|非负有限普通十进制 JSON 数或字符串，字符串须完整匹配 `-?[0-9]+(\.[0-9]+)?`。两种形式均拒绝科学计数法，拒绝布尔值和字符串内空白，负零按零处理|

ID 为区分大小写的非空字符串，不含首尾空白、C0、DEL、C1、行或段分隔符、孤立代理码。
仅使用脱敏 ID。

## 规则与边界

上限 15 套（拟议 / PENDING_POLICY_PARAM）仅计待换模具。先校验全部结构、端点和分钟数，任何此类错误均退出 1。
再按同一 from、to 的未舍入 Decimal 数值检查冲突与重复，最后检查规模和路径。

|条件|处理|
|---|---|
|同一方向出现不同数值，如示例追加 S → A 为 9|CONFLICTING_TRANSITION，每个冲突方向一条告警，指出首条和首个异值记录的数组下标（从 0 起）。优先于同值重复，跳过规模、缺边检查和求解|
|无异值冲突，但同一方向同值重复，如 6 和 "6.000"|输入错误，退出 1|
|1 至 14 套或恰好 15 套|检查起始到各模具及待换模具两两间的全部有向边|
|超过 15 套|TOO_MANY_MOLDS，跳过缺边检查和求解|
|任一所需方向缺失|MISSING_TRANSITION，仅求已知边内最优解，不补零或反推|
|已知边无法走完全程|追加 NO_PATH|
|分钟小于零 / 等于零 / 大于零|输入错误 / 允许 / 允许|

从起始模具为每个可达首站建状态，逐层加入未访问模具。
同一访问集合与末站仅保留总分钟最小者，等价时按完整 ID 序列的 Unicode 码点字典序取最小。
遍历全部末站取最小解，每套恰好一次，无返程。时间复杂度 O(n²·2ⁿ)（按状态转移计）。
Decimal 先比较原值，再对各步和合计分别 ROUND_HALF_UP 保留两位，显示值之和可能与合计不同。
求和及显示按输入位数调整精度，使用当前 Python Decimal 实现支持的最大指数范围。位数受该实现和可用内存限制，输出使用普通十进制表示。

## JSON 输出

|字段|内容|
|---|---|
|title / policy / disclaimer|标题、拟议参数标记、辅助工具声明，均为字符串|
|max_molds / required_count|上限与待换数量，整数|
|initial_mold|起始 ID|
|missing|缺边数组，每项含 from、to，时间冲突或超限时为空|
|path|含起始 ID 的完整顺序数组，无结果为空|
|steps|顺序数组，每项含 from、to、minutes（两位小数字符串），无结果为空|
|total_minutes|合计分钟，两位小数字符串，无结果为 null|
|alerts|告警数组，每项含 level（CRITICAL）、code（见边界表）、message（中文说明），无告警为空|

Markdown 报告列出风险提示、缺边、路径、合计和各步分钟。无路径结果时显示起始模具和“无测算结果”。
直接调用 Python 的 `calculate(data)` 时，异值冲突抛出 `TransitionConflict`（继承 `ValueError`），CLI 读取其 `report` 输出上述报告。

## 资源索引

- `engine.py` 命令行、校验、求解和报告。
- `test_engine.py` 边界、文档示例及命令行回归测试。
