---
name: hotline-12345-sla-deduction
display_name: "12345 政务热线工单签收/办结/回访超时计算、退单率红线与测评扣分根因对账器"
version: "1.0.0"
description: "Audit closed hotline tickets for SLA breaches, KPI rates and department deductions offline."
description_zh: "对已回访工单逐段核时，复算五项指标、退单红线与部门扣分。"
---
# 12345 政务热线工单签收/办结/回访超时计算、退单率红线与测评扣分根因对账器

适用于已办结且完成回访和评价的脱敏工单复盘。全部考核口径、默认值和覆盖值均为**拟议 / PENDING_POLICY_PARAM**。仅作辅助对账，不构成最终审计结论或责任认定。

## 命令

在技能目录执行。将下方示例保存为 input.json 即可运行文件模式。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json
```

必选且互斥的来源为 `--demo` 和 `--input <path.json>`。可选 `--format json|md` 默认 md，另有 `-h/--help`。正常输出返回 0，加入 `--strict-exit` 后任一 CRITICAL 返回 2，只有 WARN 或无预警仍返回 0。参数错误、文件不可读或输入无效返回 1，错误写入 stderr。演示含正常、WARN 和 CRITICAL 工单。

## 输入

```json
{
  "policy": {
    "caps": {"normal": {"accept_latency": 600}},
    "bounce_limit_pct": "5.00",
    "points": {"accept_latency": "1.25"}
  },
  "tickets": [
    {
      "id": "A-01",
      "department": "甲组",
      "priority": "normal",
      "received_at": "2025-01-01T08:00:00",
      "accepted_at": "2025-01-01T08:10:01",
      "resolved_at": "2025-01-01T10:10:01",
      "callback_at": "2025-01-01T10:20:01",
      "bounced": false,
      "repeated": false,
      "satisfied": true
    }
  ]
}
```

示例签收 601 秒，办结 7200 秒，回访 600 秒。签收 WARN，扣 1.25 分，得 98.75 分，严格模式返回 0。

- UTF-8 JSON 对象，可带 BOM。拒绝重复键、未知字段和 null。必填 tickets 为 1 至 100000 个对象，每单必须且只能包含示例中的全部字段。
- id 和 department 为 1 至 40 字符的脱敏字符串，仅限 ASCII 字母、数字、下划线、短横线及 U+4E00 至 U+9FFF 汉字。id 区分大小写，批内唯一。priority 取 urgent、normal、complex。
- received_at、accepted_at、resolved_at、callback_at 依次为派发到达、签收、办结、回访，同一固定时区下使用 YYYY-MM-DDTHH:MM:SS，须为有效日历时间且非递减。相邻时间相减依次得到 accept_latency、resolve_duration、callback_latency。按连续自然秒计算，不扣节假日或暂停期，不推算在途工单。
- bounced、repeated、satisfied 为 JSON 布尔值，分别表示曾退单、曾重办、评价满意。每项每单最多计一次，可并存。需由调用方确认状态与样本完整性。
- 可选 policy 对象只含可选 caps、bounce_limit_pct、points。caps 按优先级再按阶段键覆盖，points 按原因键覆盖，均可局部覆盖。上限为 1 至 99999999 整数秒，退单上限和各项扣分均为 0 至 100，最多两位小数。接受十进制 JSON 数字或同形字符串，整数部分秒数最多八位，其余最多三位，字符串可有前导零。拒绝指数、非有限值、布尔数值和负值，负零归零，秒数不可为零。

## 拟议规则与边界（PENDING_POLICY_PARAM）

|priority|accept_latency 秒|resolve_duration 秒|callback_latency 秒|任一段超过上限|
|---|---:|---:|---:|---|
|urgent|300|7200|1800|CRITICAL|
|normal|1800|86400|7200|WARN|
|complex|3600|259200|14400|WARN|

|比较项|小于上限|等于上限|大于上限|
|---|---|---|---|
|各段时长|按时|按时|每段各报一次并扣分|
|批次退单率，bounce_limit_pct 默认 5%|无加扣|无加扣|全批一次 CRITICAL，每张退单加扣|

五项指标共用总工单数为分母。分子依次为按时签收数 on_time_accept_rate、按时办结数 on_time_resolve_rate、退单数 bounce_back_rate、重办数 repeat_complaint_rate、满意数 citizen_satisfaction_rate。百分数显示两位小数，Decimal ROUND_HALF_UP。用退单数 × 100 与上限百分数 × 总单数比较，舍入不影响红线。

|points 原因键|每次默认扣分|触发|
|---|---:|---|
|accept_latency|1|签收超时|
|resolve_duration|2|办结超时|
|callback_latency|1|回访超时|
|bounced|2|曾退单|
|repeated|3|曾重办|
|dissatisfied|2|satisfied 为 false|
|bounce_redline|1|批次越线且该单曾退单|

原因累加，零扣分仍判预警。退单、重办和不满意本身仅扣分。按单上报部门归集，无法推断跨部门流转责任。满分 100，最终得分取 100 减原始扣分与 0 中较大者，各明细保留封底前的原始扣分。

## JSON 输出

所有数值均为定点十进制字符串，百分数不含百分号。其余文本为字符串。

- title、policy_status、disclaimer 分别为标题、拟议标记和辅助工具声明。policy 为补全默认值的同结构配置。
- count 为总单数。hits 和 rates 为以五项指标名为键的对象，分别给出分子和百分数。
- tickets 按输入顺序返回对象数组，每项含 id、department、priority、accept_latency、resolve_duration、callback_latency、causes（原因键数组）、deduction（本单原始扣分）。
- alerts 为预警对象数组。level 为 WARN 或 CRITICAL，code 为阶段键或 bounce_redline，ticket_id 为工单标识，批次预警为 null。无预警时为空数组。
- breakdown 按七个原因键分别返回含 count（次数）、deduction（小计）的对象。total_deduction 为原始扣分合计，score 为最终得分。
- department_ranking 为部门对象数组，每项含 department、count（工单数）、causes（七个原因键到次数的映射）、deduction（部门原始扣分）。按原始扣分降序，同分按部门 Unicode 顺序升序。
