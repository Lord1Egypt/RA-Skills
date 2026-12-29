---
name: drum-buffer-release
display_name: "瓶颈鼓缓冲绳投料排程"
version: "1.0.0"
description: "Schedule a single drum backward, derive release times and measure buffer penetration."
description_zh: "按给定作业顺序倒排单瓶颈，计算投料时点并核对实到偏差。"
---
# 瓶颈鼓缓冲绳投料排程

适用于已确定作业顺序、交期和上游耗时的单鼓计划。仅作排程辅助工具，不构成最终审计结论或投料指令。
假设连续可用、无换型时间，交期为鼓完工上限。未模拟班次、其他资源争用或实到后的重排。

## 使用示例

从仓库根目录运行。将下方 JSON 保存为 `jobs.json` 即可试算。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input jobs.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
正常输出返回 0。加 `--strict-exit` 后，存在 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。
无效参数、文件或数据返回 1，错误写到标准错误。以上三条命令预期依次返回 2、0、0。

```json
{
  "jobs": [
    {"job_id":"A","sequence":1,"drum_minutes":30,"due_time":110,"lead_minutes":20,"buffer_minutes":10,"actual_arrival":50},
    {"job_id":"B","sequence":2,"drum_minutes":30,"due_time":120,"lead_minutes":20,"buffer_minutes":10,"actual_arrival":85}
  ]
}
```

A 在 30 投料，鼓区间 [60,90)，穿透率 0%。B 在 60 投料，鼓区间 [90,120)，穿透率 50%，触发 BUFFER_USED。

## 输入约定

UTF-8 JSON（可带 BOM），根对象仅含 `jobs` 数组，1 至 10000 项。拒绝重复键和未知字段。
各时点相对同一原点，时点和时长均以分钟计。数值接受普通十进制 JSON 数字或数字字符串，
整数部分 1 至 24 位，小数部分最多 6 位，禁用指数、布尔值、空白及非有限值。负零归零。

|作业字段|约束|
|---|---|
|job_id|必填，唯一字符串，1 至 64 字符，禁止首尾空白、控制符、格式符、代理码和行段分隔符|
|sequence|必填，正整数值，按数组顺序非递减，允许跳号，倒序无效|
|drum_minutes|必填，正鼓加工时长|
|due_time|必填，正交期，各作业独立，允许不同优先顺序与交期顺序|
|lead_minutes|必填，非负上游前置时长|
|buffer_minutes|必填，非负缓冲时长|
|actual_arrival|可省略，提供时必须为非负实到时点，可早于计划或晚于交期|

## 计算与边界

从末项向前，鼓完工取交期与下一作业鼓开工的较小值，末项直接用交期。
鼓开工等于完工减鼓时长。保护到达等于鼓开工减缓冲。投料等于保护到达减前置。
穿透分钟取实到减保护到达与 0 的较大值。穿透率为穿透分钟除以缓冲再乘 100，不封顶。
全程 Decimal，比较原值，输出用 ROUND_HALF_UP。以下告警规则与阈值均为拟议 / PENDING_POLICY_PARAM。

|条件|结果|
|---|---|
|序号相等|涉及的每项 CRITICAL DUPLICATE_SEQUENCE，按数组顺序试排|
|投料 < 0|CRITICAL BEFORE_ORIGIN，保留负时点；等于或大于 0 无此告警|
|缓冲 = 0|WARNING ZERO_BUFFER，穿透率为空，仍核对迟到|
|实到 ≤ 保护到达|穿透分钟为 0，无到料告警|
|保护到达 < 实到 ≤ 鼓开工|WARNING BUFFER_USED，恰好开工时耗尽正缓冲|
|实到 > 鼓开工|CRITICAL LATE_ARRIVAL|

## 输出约定

JSON 根对象含 `skill_id`（437_drum_buffer_release）、`policy`（规则标记）、`disclaimer`（辅助声明）、
`schedule`（输入顺序的作业数组）、`alerts`（告警数组，可为空）。
每项排程含全部七个输入字段及下列字段。数值均为十进制字符串，分钟保留至多 6 位，
百分数至多 2 位，不带百分号，去除无意义小数零。缺实到时实到及两项穿透值均为 null。

|新增字段|含义|
|---|---|
|release_time|投料时点|
|protected_arrival|保护到达时点|
|drum_start、drum_end|鼓开工、完工时点，左闭右开|
|penetration_minutes、penetration_pct|穿透分钟、穿透率，零缓冲时仅比率无法计算|

每项告警含字符串 `job_id`、`level`（WARNING 或 CRITICAL）、`code`、`message`。
Markdown 含排程表、风险提示、规则标记与声明，空值显示为 “—”。

## 资源索引

- `engine.py` 提供命令行、演示和报告。
- `test_engine.py` 覆盖排程边界、输入校验及命令行行为。
- `SKILL.md` 提供接口与试算样例。
