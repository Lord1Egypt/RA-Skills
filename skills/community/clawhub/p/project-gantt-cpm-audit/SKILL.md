---
name: project-gantt-cpm-audit
display_name: "咨询与信息化项目里程碑甘特图关键路径（CPM）工期复算、浮时校验与延期连锁影响测算器"
version: "1.0.0"
description: "Audit WBS dependencies, CPM dates, floats, critical paths and cascading delivery delays."
description_zh: "复算咨询与信息化项目任务工期、关键路径、浮时及延期后的里程碑与交付偏移。"
---
# 项目甘特图 CPM 审计

适用于投标排期复核、实施计划评审及延期情景测算。合同期限等项目参数均标记为拟议 / PENDING_POLICY_PARAM。仅供辅助复算，不构成最终审计结论或合同认定。

## 调用

在仓库根目录使用 Python 3.10+。从 `--demo` 与 `--input <path.json>` 中必选其一。`--format` 支持 `json` 和 `md`，默认 md。`-h` 或 `--help` 查看帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input plan.json --format json --strict-exit
```

输入无效时向标准错误输出诊断，退出 1。有效报告默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARNING 或无提示仍退出 0。演示的基线正好 8 天，情景超期 1.5 天。

## 输入示例 plan.json

```json
{
  "start_date": "2026-04-01",
  "contract_deadline": 6,
  "tasks": [
    {"id": "A", "duration": "2.5"},
    {"id": "B", "duration": 4},
    {"id": "M", "duration": 0, "predecessors": ["A", "B"]}
  ],
  "actual_delays": {"A": 2}
}
```

基线关键路径 B → M，A 的总浮时和自由浮时均为 1.5 天。情景关键路径 A → M，M 完成推迟 0.5 天，总工期 4.5 天，交付日期 2026-04-05，仅 WARNING，严格模式退出 0。

|字段|约束|
|---|---|
|contract_deadline|必填，自起点起算的非负合同天数|
|tasks|必填，1 至 10000 个任务对象，顺序不限|
|tasks[].id|必填，区分大小写且唯一，1 至 64 个 ASCII 字母、数字、下划线、基本汉字 U+4E00 至 U+9FFF、点或短横线，首位不能为点或短横线|
|tasks[].duration|必填，任务天数，零可表示里程碑|
|tasks[].predecessors|可选，直接前置 ID 数组，默认空，不可重复|
|start_date|可选，公历 YYYY-MM-DD 零时，年份 0001 至 9999，交付日期也须在此范围|
|actual_delays|可选对象，键为已知任务 ID，值为非负追加天数，未列任务追加零。传空对象也复算情景|

只接受 UTF-8 JSON 对象，可含 BOM。拒绝重复键、多余字段、布尔值及非有限数。天数可用 JSON 数值或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串，绝对值至多 1000000，Decimal 指数不得小于 -12。计算精度 50 位，ROUND_HALF_UP，直接加减保留精确结果。天数输出均为普通十进制字符串，去掉小数尾零，负零归零。

## JSON 输出

- 顶层 `title`、`policy`、`disclaimer` 为标题、参数标签及声明字符串。`start_date` 为输入日期或 null，`contract_deadline` 为合同天数。`alerts` 为对象数组，含 `level`（CRITICAL 或 WARNING）、`code` 和中文 `message`。
- `baseline` 与 `scenario` 为计划对象。未提供 actual_delays 时 scenario 为 null。网络有严重错误时两者均为 null。
- 每个计划含 `total_duration` 总工期、`delivery_date` 交付所在公历日（起点加总工期整数部分，无起点为 null）、`delivery_slip` 相对基线交付推迟天数、`overrun` 超期天数（最小零）、`tasks` 及以下三个路径字段。
- `critical_roots` 为关键起点 ID 数组，`critical_successors` 将每个关键 ID 映射到紧接的关键后继 ID 数组。自起点沿表走到空数组即一条完整路径。`critical_paths` 为所有完整路径的 ID 二维数组，展开合计超过 50000 个 ID 时为 null，仍可从前两字段读取全部路径。
- 计划的 `tasks` 以 ID 为键。每项含 `duration` 本计划工期、`es` 最早开始、`ef` 最早完成、`ls` 最迟开始、`lf` 最迟完成、`total_float` 总浮时、`free_float` 自由浮时、`critical` 是否关键（布尔）、`start_slip` 与 `finish_slip` 相对基线的开始和完成推迟天数。基线各推迟量均为零。

## 规则与边界

采用连续自然天，起点为第 0 天，仅支持完成后立即可开始的依赖。正推 ES 取前置 EF 最大值，无前置取零，EF = ES + 工期。项目工期取最大 EF。逆推 LF 取后继 LS 最小值，终端取项目工期，LS = LF − 工期。总浮时 = LS − ES，自由浮时 = 最小后继 ES − EF，终端以项目工期替代后继 ES。总浮时为零即关键，仅连接上游 EF 等于下游 ES 的关键任务。合同期限独立比较。情景将追加天数加到各自工期后重新正推和逆推，汇合点取最晚完成时间。

|条件|结果|
|---|---|
|重复任务 ID、未知延期 ID、负延期或负期限|输入无效|
|范围内工期 < 0、前置不存在、环含自环|CRITICAL，分别为 NEGATIVE_DURATION、UNKNOWN_PREDECESSOR、CYCLE|
|工期 = 0 或 > 0|正常参与排程|
|总工期 < 或 = 期限|该计划无超期提示|
|总工期 > 期限|CRITICAL，BASELINE_OVERRUN 或 SCENARIO_OVERRUN|
|追加均为零或未传|无延期提示|
|有正追加|WARNING，DELAY，即使浮时足以吸收也提示|

不推断节假日、资源冲突、时区、并行赶工或责任归属。日期只显示所在日，日内偏移以天数字段为准。浮时由依赖关系复算，不读取外部软件的浮时列。
