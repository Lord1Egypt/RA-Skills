---
name: outsource-manmonth-payroll
display_name: "软件驻场与劳务外包人月工时核销、加班系数复算、替换扣款与毛利率底线测算器"
version: "1.0.0"
description: "Reconcile monthly staffing hours, overtime approvals, vendor deductions and gross margin."
description_zh: "单月驻场工时换算人月，复算加班计费、替换与空岗扣款，检查项目毛利率底线。"
---
# 软件驻场与劳务外包人月工时核销、加班系数复算、替换扣款与毛利率底线测算器

适用于月度对账、外包商扣款复核与报价压力测试。仅供辅助测算，不构成最终审计结论或结算依据。所有默认值、可配阈值、系数及扣款口径均为**拟议 / PENDING_POLICY_PARAM**，使用前应核对合同。

## 运行

在技能目录使用 Python 3.10+。将下方示例另存为 input.json 可复算。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。有效输入默认退出 0，指定 `--strict-exit` 后有 CRITICAL 退出 2，无风险或只有 WARNING 仍为 0。参数或输入错误退出 1，错误写入标准错误。演示含严重风险。

## 输入示例

```json
{
  "start": "2026-04-01",
  "end": "2026-04-30",
  "policy": {"margin_floor_pct": 20, "weekday_cap": 4},
  "staff": [
    {
      "id": "S1",
      "monthly_rate": 17400,
      "labor_cost": 12000,
      "workdays": "20.25",
      "required_role": "senior",
      "actual_role": "senior",
      "replacement": "approved",
      "vacancy_days": 2,
      "overtime": {"weekday": {"hours": 4, "approved_hours": 4}}
    }
  ]
}
```

示例常规 162 小时，加班折算 6 小时，收入 16800.00 元，扣款 0.00 元，毛利 4800.00 元，毛利率 28.5714%，仅 GRACE 提醒，严格模式退出 0。

## 输入约束

UTF-8 JSON 对象，可带 BOM。各级禁止重复键、多余字段和缺少必填项。数值可用普通十进制 JSON 数字或数字字符串，整数部分 1 至 9 位，通常最多 2 位小数，非负，负零归零。拒绝布尔、指数、非有限数和空白。金额单位元，上限 999999999.99。仅使用脱敏岗位编号。

- 根对象必填 start、end（YYYY-MM-DD，同一自然月，含首尾，允许同日）、staff（1 至 1000 个岗位对象），可选 policy 对象。
- 岗位必填 id（大写 S 后接 1 至 6 位 ASCII 数字，按原串唯一）、monthly_rate（正数人月单价）、labor_cost（当期实际人工总成本，含加班）、required_role 与 actual_role（各取 junior 或 senior）、replacement（none、approved 或 unauthorized）、vacancy_days（空岗天数，至多期间天数）。
- 岗位还须二选一填写 workdays（常规天数）或 hours（常规小时）。常规小时等于天数乘日标准或直接取 hours，不得超过标准月小时或非空岗天数乘日标准。非空岗天数为期间天数减空岗天数。
- 岗位可选 overtime 对象，weekday、weekend、holiday 三键均可省略，缺省类按零计。每个已给类别必填 hours、approved_hours，均至多 744 小时，审批量不得大于申报量。常规加全部申报加班不得超过非空岗天数乘 24。

### policy 可选字段（拟议 / PENDING_POLICY_PARAM）

|字段|默认值|范围|
|---|---:|---|
|standard_workdays|21.75|大于 0 至 31 天|
|hours_per_day|8|大于 0 至 24 小时|
|weekday_cap / weekend_cap / holiday_cap|20 / 16 / 8|各 0 至 744 小时，每岗本期独立上限|
|grace_days|2|0 至 31 天|
|replacement_fee / vacancy_daily_fee / mismatch_fee|2000.00 / 500.00 / 1500.00|金额范围内，分别按次、超期天数、岗位计|
|margin_floor_pct|15|0 至 100，最多 4 位小数，15 表示 15%|

## 复算与边界

标准月小时为 standard_workdays × hours_per_day。常规人月为常规小时除以标准月小时。各类加班取审批小时和上限的较小值，工作日、周末、节假日分别乘 1.5、2.0、3.0。折算小时加常规小时得到计费小时，再除以标准月小时得到计费人月。单岗收入按单价乘计费小时再除以标准月小时，允许加班使计费人月超过 1。

|判定|小于|等于|大于|
|---|---|---|---|
|申报对审批|输入错误|通过|OT_UNAPPROVED|
|申报对类别上限|通过|通过|OT_CAP|
|空岗对宽限|正数报 GRACE|正数报 GRACE|VACANCY，超出部分乘每日扣款|
|项目毛利率对底线|LOW_MARGIN|通过|通过|

unauthorized 触发 REPLACEMENT 并扣一次替换费。要求 senior 实到 junior 触发 MISMATCH 并扣一次降级费。三项扣款叠加，零费率仍检查违规。GRACE 为 WARNING，其余风险均为 CRITICAL，可同时触发。收入为零报 ZERO_REVENUE，毛利率为 null，跳过底线比较。

使用 Decimal，60 位有效精度，ROUND_HALF_UP。单岗收入及各扣款先舍入到分后汇总。项目毛利为总收入减人工总成本再减总扣款，毛利率百分数为毛利乘 100 除以总收入，比较底线用交叉乘法。人月显示 6 位小数，毛利率显示 4 位小数，显示值不参与后续计算。

## 输出 JSON 与 Markdown

JSON 中所有数值为定点十进制字符串，金额两位小数。Markdown 展示中文汇总、岗位核销、加班明细与风险。两种格式均使用定点表示，遵循以下显示规则。

- 金额包括 policy 的 replacement_fee、vacancy_daily_fee、mismatch_fee，默认值、整数和零也保留两位小数。输入超过两位小数时拒绝，不自动舍入。
- standard_hours、regular_hours、billable_hours、weighted_hours 统一保留四位小数，可完整表示天数与日工时的乘积。申报、审批、核准小时及工时上限最多两位小数。
- 常规与计费人月保留六位小数，项目毛利率保留四位小数。收入为零时，JSON 的 gross_margin_pct 为 null，Markdown 显示“不可计算”。

JSON 字段如下。

- 根对象含 title、policy_status（拟议 / PENDING_POLICY_PARAM）、disclaimer、start、end、policy（补齐上表全部字段）、standard_hours（标准月小时）、staff、totals、alerts。
- staff 数组按输入顺序，每项含 id、monthly_rate、regular_hours、man_months、overtime、billable_hours、billable_man_months、vacancy_days、excess_days（超期天数）、deductions、penalties（扣款合计）、labor_cost、billable_revenue。
- overtime 始终含 weekday、weekend、holiday，各含 hours、approved_hours、factor、accepted_hours（核准小时）、weighted_hours（折算小时）。deductions 含 replacement、vacancy、mismatch 三项金额。
- totals 含 billable_revenue、labor_cost、penalties、gross_profit、gross_margin_pct（可为 null）。
- alerts 为数组，无风险时为空。每项含 id（项目级为 null）、level、code、message。

每岗每期按一次替换状态、一个实到等级和累计空岗天数处理。输入为汇总记录，无法核验逐日排班、节假日归类、人员跨岗重叠、审批凭证或合同真实性。短期间仍使用完整标准月分母和本期配置上限，不自动按天调整。
