---
name: postmortem-recurrence-actions
display_name: "事故复发与整改逾期追踪"
version: "1.0.0"
description: "Review offline incident timelines, group confirmed causes and rank overdue actions by subsequent downtime."
description_zh: "按离线事件计算响应和恢复耗时，归组同因复发，按后续停机量排列逾期整改。"
---
# 事故复发与整改逾期追踪

适用于事故复盘、值班交接、整改台账检查。仅作离线辅助工具，须经专业复核，不构成最终审计结论。
全部规则、阈值和分级均为 **拟议 / PENDING_POLICY_PARAM**。请仅输入脱敏标识。

## 使用示例

在技能目录使用 Python 3.10+。以下 JSON 可作为 input.json。

```json
{
  "as_of": "2026-01-01T12:00:00Z",
  "window_hours": "2",
  "incidents": [
    {"id":"I1","confirmed_cause":"队列","events":[
      {"type":"START","at":"2026-01-01T08:00:00Z"},
      {"type":"ACK","at":"2026-01-01T08:01:00Z"},
      {"type":"RESTORE","at":"2026-01-01T08:20:00Z"}]},
    {"id":"I2","confirmed_cause":"队列","events":[
      {"type":"START","at":"2026-01-01T10:00:00Z"},
      {"type":"ACK","at":"2026-01-01T10:02:00Z"},
      {"type":"RESTORE","at":"2026-01-01T10:30:00Z"}]}
  ],
  "actions": [
    {"id":"A1","incident_id":"I1","due_at":"2026-01-01T09:00:00Z"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例 I1、I2 恰好相隔 2 小时，组成复发组。A1 逾期 180.00 分钟，后续停机 30.00 分钟，严格模式退出 2。
`--demo` 与 `--input <path.json>` 必选其一，`--format json|md` 默认 md。
成功默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，无风险或只有 WARNING 返回 0。
参数或输入错误返回 1，错误写入标准错误。可用 `-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8，可带 BOM。所有对象拒绝重复键、额外字段和缺失必填字段。除注明外均必填。
时间为有效 UTC 秒级字符串 YYYY-MM-DDTHH:MM:SSZ。标识仅用 1 至 64 个汉字（U+4E00 至 U+9FFF）、ASCII 字母、数字、下划线或短横线，区分大小写。事故和整改 id 全局唯一。

|对象|字段与约束|
|---|---|
|根|as_of 快照时间，incidents 非空事故数组，actions 整改数组（可空）|
|根可选|window_hours 复发窗口小时，默认 720，拟议 / PENDING_POLICY_PARAM。非负普通十进制数或数字字符串，整数部分最多 18 位，小数最多 6 位，负零归零，拒绝指数、布尔及非有限值|
|事故|id 标识，confirmed_cause 已确认根因标识或 null（未确认），events 非空事件数组|
|事件|type 按 START 起报、可选 ACK 响应、可选 RESTORE 恢复排列，各最多一次。at 时间非递减且不晚于快照|
|整改|id 标识，incident_id 引用事故，due_at 到期时间，可选 completed_at 完成时间。两者不得早于关联事故起报，完成不得晚于快照，未完成省略 completed_at|

## 规则和边界（拟议 / PENDING_POLICY_PARAM）

|条件|小于|等于|大于|
|---|---|---|---|
|同一确认根因相邻起报间隔与窗口|同组|同组|另起组|
|未完成整改的快照与到期时间|未逾期|未逾期|CRITICAL|
|后续同因起报与整改到期时间|不计|不计|纳入追踪|

- 事故按起报、id 升序。相邻滚动连接，允许同秒起报，组首尾可超出窗口。未恢复也可归组。未确认根因不匹配。
- 已完成整改无论早晚均退出当前排名。排名独立于复发窗口，追踪至快照。以起报至恢复为停机区间，逐项合并重叠，不累加未恢复时长。多项整改可能关联同一事故，不宜跨项相加，时间关联不证明因果。
- 按已恢复停机秒数降序，未知置末，同值按到期、整改 id 升序。Decimal 精确比较，分钟仅在输出时 ROUND_HALF_UP 至两位。

## JSON 输出

|对象|字段|
|---|---|
|根|policy 拟议标记，disclaimer 复核声明，as_of 快照，window_hours 规范化十进制字符串，以下四个数组|
|incidents 每项|id、confirmed_cause 同输入，status 为 OPEN 或 RESTORED，ack_minutes、restore_minutes 分别从 START 算至 ACK、RESTORE，缺失对应事件为 null|
|recurrence_groups 每项|confirmed_cause、incident_ids（按起报排序，含首例，至少两例）。按组首出现顺序输出|
|overdue_actions 每项|id、incident_id、due_at 同输入，overdue_minutes 到期至快照，downtime_minutes 合并停机量，restored_ids、open_ids 分列符合条件的已恢复与未恢复事故标识数组。未确认根因时停机量为 null，两数组为空|
|alerts 每项|level、code、id。WARNING 对应 OPEN 未恢复、NO_ACK 无响应记录、RECURRENCE 复发（组内首例之后），id 为事故。CRITICAL 对应 OVERDUE，id 为整改|

分钟值均为字符串或上述 null，Markdown 以破折号表示缺值。

## 资源索引

- `engine.py` 离线命令行引擎和脱敏演示。
- `test_engine.py` 标准库单元测试、示例和 CLI 验证。
