---
name: headcount-hiring-vacancies
display_name: "编制缺口与招聘能力测算"
version: "1.0.0"
description: "Offline role-level staffing, hiring funnel, interview capacity and vacancy-day estimates."
description_zh: "按岗位滚动在岗人数，倒推招聘需求并估算面试缺口和空缺人天。"
---
# 编制缺口与招聘能力测算

适用于离线编制复盘、招聘排期及资源分配。仅作辅助测算，须经专业人员复核，不构成最终审计结论。
所有业务规则、转化率、延迟及预警阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在本目录使用 Python 3.10+，仅需标准库。把下方 JSON 保存为 plan.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input plan.json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 json。
正常或仅 WARNING 返回 0。CRITICAL 默认返回 0，启用 `--strict-exit` 后返回 2。
参数、文件或输入错误返回 1，错误写入标准错误。可用 `-h` 或 `--help` 查看帮助。

```json
{
  "days": 7,
  "roles": [{
    "role_id": "岗位甲",
    "positions": 12,
    "staffed": 10,
    "exits": 1,
    "transfers_out": 1,
    "transfers_in": 1,
    "confirmed_starts": 1,
    "target_starts": 2,
    "delay_days": 3,
    "recruiters": 1,
    "interviews_per_day": 2,
    "application_to_interview": "0.25",
    "interview_to_offer": "0.5",
    "offer_to_start": "0.5"
  }]
}
```

示例滚动在岗 10 人，需申请 32 人、面试 8 人、发出 4 份录用通知。
第 5、7 天各新增 1 人，累计空缺 10 人天，无预警。

## 输入约定

UTF-8 JSON 对象，可带 BOM。上述字段全部必填，拒绝重复键及额外字段。
数值可为普通十进制数或同形字符串，整数部分最多 19 位，除零外无前导零，小数最多 12 位。
JSON 数字和数字字符串均拒绝科学计数法（`e` 或 `E`）、非有限数和前导正号。
拒绝布尔值和数字字符串中的空白。负零归零。所有字段名和字符串值均拒绝
控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义的字符。
除转化率外均为 0 至 10^18 的整数，可带全零小数部分。

|字段|含义与约束|
|---|---|
|days|测算期 1 至 3660 天|
|roles|1 至 1000 个岗位对象，以下字段逐岗填写|
|role_id|唯一脱敏字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|positions / staffed|编制数 / 变动前在岗人数|
|exits / transfers_out|离职 / 调出，人员不重叠，合计不得超过原在岗|
|transfers_in / confirmed_starts|调入 / 已确认入职，均计在期初|
|target_starts|另需新增到岗人数，不含已确认入职|
|delay_days|面试至到岗的整天延迟，允许超过测算期|
|recruiters / interviews_per_day|本岗位专属招聘人数 / 每人每天可面试人数|
|application_to_interview / interview_to_offer / offer_to_start|申请到面试、面试到录用通知、通知到到岗的比例，各在 (0,1]|

## 输出与测算规则

JSON 顶层含 policy（拟议标记）、disclaimer（免责声明）、days（测算天数）、
roles（按输入顺序的结果数组）、alerts（预警数组）。所有数值输出为无小数尾零的整数字符串。
Markdown 展示相同结果。两张表及风险提示中的 `role_id` 均用行内代码显示，
保留下划线等原始字符，使 `R` 和 `_R_` 在渲染后仍可区分。以下为每个 roles 结果对象的全部字段。

|字段|算法|
|---|---|
|role_id / target_starts|岗位标识 / 新增目标|
|rolled_staffed|原在岗减离职和调出，加调入和已确认入职|
|vacancies|编制减滚动在岗，下限 0|
|offers / interviews / applications|从目标依次除以到岗率、发通知率、面试率，每步向上取整|
|interview_days|测算天数减延迟，下限 0|
|interview_capacity|有效面试天数乘招聘人数乘每人日面试量|
|interview_shortfall|面试需求减容量，下限 0|
|projected_starts|期末累计新增到岗，上限为目标|
|closing_staffed / closing_vacancies|滚动在岗加预计新增 / 编制减期末在岗且下限 0|
|vacancy_days|每日到岗后剩余空缺之和，单位为人天|

使用 Decimal，精度 80，常规舍入 ROUND_HALF_UP。人数需求用商和余数补足整人。
假定申请供应充足，每天尽早面试，累计面试最多达到需求。第 d 天使用前 max(0, d − 延迟)
天的累计面试量，乘发通知率向下取整，再乘到岗率向下取整。到岗当天不再计空缺。
不模拟节假日、跨岗位共享招聘人员或期中异动。超编冲突仍按输入推演，不自动调整目标。

每条预警含 role_id、level、code、message（中文说明）。无预警时 alerts 为空数组。

|比较|小于|等于|大于|
|---|---|---|---|
|滚动在岗加目标 与 编制|WARNING LOW_TARGET|正常|CRITICAL OVER_PLAN|
|面试需求 与 容量|正常|正常|CRITICAL INTERVIEW_GAP|
|延迟 与 测算天数|有有效面试日|有效天数为零|有效天数为零|

## 资源索引

- `engine.py` 提供离线 CLI、脱敏演示及报告。
- `test_engine.py` 提供 unittest 边界与命令行测试。
