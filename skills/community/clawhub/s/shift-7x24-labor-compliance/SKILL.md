---
name: shift-7x24-labor-compliance
display_name: "7×24 运维值守与安保巡逻排班冲突检测、法定工时上限与换班最小间隔审计器"
version: "1.0.0"
description: "Offline roster audit for hourly coverage, shift conflicts, rest, consecutive days and estimated overtime."
description_zh: "离线核验运维、安保、物业排班，逐岗检查全天覆盖并估算个人周工时与月加班。"
---
# 7×24 排班辅助审计

适用于 NOC、安保巡逻及物业值守排班复核。仅为辅助工具，不构成最终审计或法律意见。
全部岗位最低人数、固定日标准、默认值和自定义阈值均标记为 **拟议 / PENDING_POLICY_PARAM**。

## 调用

在仓库根目录使用 Python 3.10+。以下命令中的 roster.json 为使用者提供的 UTF-8 文件，可含 BOM。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input roster.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
```

--demo 与 --input 路径必选其一，路径 - 从标准输入读取。--format 选 json 或 md，默认 md。
-h 或 --help 显示帮助。正常输出到标准输出，默认退出 0。--strict-exit 遇任意 CRITICAL 返回 2，
仅 WARN 或无预警返回 0。参数、文件或输入错误写标准错误并返回 1。演示触发 REST、OVERLAP、COVERAGE。

## 输入示例

```json
{
  "start_date": "2026-06-01",
  "end_date": "2026-06-01",
  "roles": {"NOC": 1},
  "thresholds": {"min_rest_hours": 12, "max_streak": 6, "weekly_hours": 40, "monthly_overtime_hours": 36},
  "shifts": [
    {"id":"S1","staff":"A","role":"NOC","start":"2026-06-01T00:00","end":"2026-06-01T08:00"},
    {"id":"S2","staff":"B","role":"NOC","start":"2026-06-01T08:00","end":"2026-06-01T16:00"},
    {"id":"S3","staff":"C","role":"NOC","start":"2026-06-01T16:00","end":"2026-06-02T00:00"}
  ]
}
```

示例核验 24 个时段，3 人各 8.0000 小时，估算加班均为 0.0000，alerts 为空，严格模式退出 0。

## 输入约束

- 根对象必填 start_date、end_date、roles、shifts。仅 thresholds 可省略。各对象禁止重复键、未知字段。
- start_date、end_date 为 YYYY-MM-DD，含首尾共 1 至 366 天，结束日须有可表示的次日。
- roles 为 1 至 32 个岗位标识到最低人数的映射，每岗整数 1 至 10000。shifts 为 0 至 10000 项数组，空数组表示全缺岗。
- 每项必填全局唯一班次 id、员工 staff、已定义岗位 role 和 start、end。标识符为 1 至 32 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字，区分大小写。仅使用脱敏代号。
- 时间为同一本地时钟 YYYY-MM-DDTHH:MM，左闭右开，完全落在审计期内，可到末日次日零点。每班大于 0 且不超过 24 小时。允许乱序提交。
- 数值可用 JSON 数字或十进制字符串，整数部分 1 至 6 位，允许负零归零，最多两位小数，禁止指数、布尔值和非有限值。整数按数值判断。
- thresholds 为对象，各键均可省略。以下为拟议 / PENDING_POLICY_PARAM，区间含端点。

|键|默认|范围|触发条件|
|---|---:|---|---|
|min_rest_hours|11|0 至 168 小时|间隔小于阈值，REST|
|max_streak|6|整数 1 至 366 天|每段首次超过，STREAK|
|weekly_hours|40|0.01 至 168 小时|周工时超过，WEEKLY|
|monthly_overtime_hours|36|0 至 36 小时|月估算加班超过，MONTHLY|

相等均不触发。每岗每整点小时内按所有交接点分段，任何一段人数低于要求即报一次 COVERAGE。
同一员工同岗重复只计一人，跨岗重叠期间各岗均不计该人。按开始、结束、编号排序，
每个重叠新班次报一次 OVERLAP，引用此前结束最晚的班次。首尾相接只检查休息。跨午夜按实际占用日期计连勤，零点结束不占次日。

个人工时取时间并集。周一零点换周，每日按先后将最多 8 小时且不超过剩余周标准的部分计入常规工时，
其余按工作日归入自然月加班，跨月同周不重置周额度。按分钟精确比较，小时展示四位小数 ROUND_HALF_UP。
《劳动法》第四十一条一般情形下月延长工时上限为 36 小时，配置只可收紧该上限。
日周标准参考《国务院关于职工工作时间的规定》第三条。周超标提示复核。
未核验每日延时限制、特殊工时审批、法定节假日、休息日调休、休息扣除及法定例外。
仅统计输入期，首尾不完整的周、月及跨界休息可能漏报，须结合完整考勤人工复核。

## JSON 输出

根对象包含 skill_id（55_shift_7x24_labor_compliance）、policy（拟议 / PENDING_POLICY_PARAM）、
disclaimer（辅助工具声明）、start_date、end_date、thresholds（上述四键的十进制字符串）、
daily_regular_hours（固定字符串 8）、roles（整数人数映射）、slots_per_role（每岗整小时段数，整数）、
employees、alerts 两个数组。

employees 每项含 staff、longest_streak（整数天）、weekly_hours（周一日期到小时字符串映射）、
monthly_overtime_hours（YYYY-MM 到加班小时字符串映射），仅列有工作的周期。
alerts 每项含 level 和 code 字符串，另含下表全部对应字段。时间与输入同格式，小时为字符串。

|code|level|其余字段|
|---|---|---|
|COVERAGE|CRITICAL|role、slot（整点）、first_gap（首次不足）、minimum（最低实到整数）、required（要求整数）|
|OVERLAP|CRITICAL|staff、previous_id、shift_id、start、end（重叠区间）|
|REST|CRITICAL|staff、previous_id、shift_id、gap_hours|
|STREAK|CRITICAL|staff、date（首次超限日期）|
|WEEKLY|WARN|staff、week（周一日期）、hours|
|MONTHLY|CRITICAL|staff、month（YYYY-MM）、overtime_hours|
