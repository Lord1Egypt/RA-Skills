---
name: campus-timetable-lab-audit
display_name: "高校/职教多度量（节次/天/周）智能排课、教师/教室/实验室三维冲突与利用率审计器"
version: "1.0.0"
description: "Audit mixed-unit schedules, resource collisions, laboratory limits, teaching hours and utilization offline."
description_zh: "将节次、整天和整周课表展开，核对师生场地冲突、实验安全、周负荷、转场间隔与大纲学时。"
---
# 高校与职教课表审计

适用于发布课表前、集中实训插班后或学期学时复核时。仅作排课复核辅助工具，不构成最终审计结论。
所有阈值与判定口径均为拟议 / PENDING_POLICY_PARAM。示例为虚构数据，请按已确认的校内口径填报。

## 使用示例

Python 3.10+，在本目录运行。必选 `--demo` 或 `--input <path.json>` 之一。
`--format json|md` 默认 md。输入或参数错误返回 1，诊断写入标准错误。
有效输入默认返回 0，加 `--strict-exit` 后存在 CRITICAL 返回 2，无风险或只有 WARNING 返回 0。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

将下面内容保存为 UTF-8 的 sample.json。此例返回 0，实验室开放 4 节，使用 2 节，时间利用率 50.00%，座位占用率 75.00%。

```json
{
  "weeks": 1, "days": 2, "hours_per_period": 1, "min_gap_minutes": 15,
  "periods": [{"start": 480, "end": 525}, {"start": 540, "end": 585}],
  "rooms": [
    {"id": "R", "type": "general", "campus": "A", "seats": 30},
    {"id": "L", "type": "cnc", "campus": "B", "seats": 24, "stations": 9, "max_per_station": 2}
  ],
  "teachers": [{"id": "T", "max_weekly_hours": 3}],
  "courses": [
    {"id": "C", "cohort": "G", "enrolled_students": 18, "required_hours": 1},
    {"id": "F", "cohort": "G", "enrolled_students": 18, "required_hours": 2, "lab_type": "cnc"}
  ],
  "sessions": [
    {"id": "S", "course": "C", "teacher": "T", "room": "R", "unit": "period",
     "week_start": 1, "week_end": 1, "weekday": 1, "period_start": 1, "period_end": 1},
    {"id": "D", "course": "F", "teacher": "T", "room": "L", "unit": "day",
     "week_start": 1, "week_end": 1, "weekday": 2}
  ],
  "blackouts": []
}
```

## 输入约定

根对象字段全部如示例。拒绝未知字段、重复键、未登记引用和同一数组内重复 id。
代号（含类型、校区和班级）区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，请仅使用脱敏代号。
数值可为 JSON 数或十进制字符串，整数部分最多七位、小数最多六位，默认范围 0 至 1000000。
拒绝布尔、指数与非有限数。负零归零。整数项允许数值等同整数的小数。
除 periods 外各数组最多 10000 项，仅 sessions、blackouts 可空。两者合计最多展开 200000 节。

|字段|含义与校验|
|---|---|
|weeks / days|整数 1–53 周，每周连续教学日 1–7 天，从星期一开始|
|periods|每日相同的 1–48 节，按序从 1 编号。start、end 为午夜起整数分钟，0 ≤ start < end ≤ 1440，前节结束 ≤ 后节开始|
|hours_per_period / min_gap_minutes|每节折算学时 (0,24]，跨校区最短间隔 [0,1440] 分钟|
|rooms|id、campus、type、正整数 seats。general 为普通教室，禁止工位字段。其他类型视为实验室，必须有正整数 stations 和正数 max_per_station（每工位人数）|
|teachers|id、max_weekly_hours（周学时上限）|
|courses|id 为单个教学班的课程代号，cohort 为班级，正整数 enrolled_students、正数 required_hours。可选 lab_type 要求指定实验室类型，禁止 general|
|sessions|id、course、teacher、room 及时间字段，每条对应一门课、一位教师和一间场地|
|blackouts|axis 取 teacher、cohort、room，resource 为该维度已登记代号，另填时间字段。重叠禁排取并集|

时间字段必填 unit、week_start、week_end。周、星期与节次均为从 1 开始的整数，起止均含，须按序且在教学日历内。

- period 另填 weekday、period_start、period_end，每周重复。
- day 仅另填 weekday，覆盖该日全部节次。
- week 无其他时间字段，覆盖各周全部教学日及节次。

## 规则与边界

|代码|触发条件|等级|
|---|---|---|
|TEACHER_CONFLICT / COHORT_CONFLICT / ROOM_CONFLICT|同周、日、节同一资源多次排入，后续各条与首条比较|CRITICAL|
|BLACKOUT|命中对应资源禁排节次|CRITICAL|
|CAPACITY / STATION_LIMIT|人数分别大于座位数或实际实验室工位数 × 每工位人数，等于通过|CRITICAL|
|LAB_TYPE|指定类型与实际类型不完全相等|CRITICAL|
|WEEKLY_LOAD|教师当周已排学时大于上限|CRITICAL|
|COMMUTE|同教师或班级同日相邻已排节次跨校区，后开始减前结束小于最短间隔，等于通过|WARNING|
|SHORTFALL / SURPLUS|课程已排学时小于 / 大于要求，等于通过|CRITICAL / WARNING|

人数和类型按排课记录检查。转场含空节时间，重排时每个边界仅列一对跨区证据。
同一课程或教师按不同周日节去重后乘每节学时，保留禁排与冲突安排，反映计划量。
不自动调课，不推断节假日、实际出勤、设备状态或真实路程。

## 输出

JSON 根对象含 title、policy、disclaimer 三个字符串及以下数组。Markdown 展示对应风险和三张表。
周与节数为 JSON 整数，学时与差额为普通十进制字符串。百分比为两位小数字符串，Decimal ROUND_HALF_UP，分母为零时为 null（表中为 —）。

|数组|每项字段|
|---|---|
|alerts|level（CRITICAL 或 WARNING）、code（见上表）、message（中文证据）|
|weekly|teacher、week、hours、max_hours，仅列有课的教师周|
|credits|course、scheduled_hours、required_hours、difference（已排减要求），含未排课程|
|utilization|room、type、available_slots、used_slots、time_pct、seat_pct，含闲置场地|

开放节数为周数 × 每周教学日 × 每日节数减场地禁排节数。只计开放节内的安排。
时间利用率为去重已用节数 ÷ 开放节数 × 100。座位占用率为各记录逐节报名人次总和 ÷（座位数 × 去重已用节数）× 100，超订可超过 100%。

## 资源索引

- `engine.py` 离线命令行和内置混合排课演示。
- `test_engine.py` 边界、异常输入、文档示例与 CLI 回归测试。
