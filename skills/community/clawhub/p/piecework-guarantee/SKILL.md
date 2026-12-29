---
name: piecework-guarantee
display_name: "计件工资保底补差核算"
version: "1.0.0"
description: "Pool accepted piecework earnings by period, sum positive shortfalls and flag duplicate tickets."
description_zh: "按保底周期汇总单人计件收入，核算保底补差并检查重复工票。"
---
# 计件工资保底补差核算

适用于单人、同一币种的工票核对和工资试算。小时保底标准均为**拟议 / PENDING_POLICY_PARAM**，无默认值。
本工具仅辅助核算，不构成最终审计结论，须由人工复核。

## 使用示例

在技能目录用 Python 3.10+ 执行。将下方 JSON 保存为 UTF-8 的 input.json（允许 BOM）。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "periods": [
    {"period_id":"甲","hours":8,"hourly_floor":"20.00","tickets":[
      {"ticket_id":"A1","accepted_units":30,"task_rate":3},
      {"ticket_id":"A2","accepted_units":"12.5","task_rate":4}
    ]},
    {"period_id":"乙","hours":4,"hourly_floor":20,"tickets":[
      {"ticket_id":"B1","accepted_units":20,"task_rate":6}
    ]}
  ]
}
```

甲期收入 140.00 元，补差 20.00 元。乙期收入 120.00 元，超过保底的 40.00 元不抵扣甲期缺口。
示例合计收入 260.00 元，补差 20.00 元，应付 280.00 元，严格模式返回 0。
内置演示含重复工票 A1，暂停核算，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 可选，开启后 CRITICAL 返回 2。其余有效报告返回 0，输入或参数错误向 stderr 报错并返回 1。
`-h` 或 `--help` 显示帮助。

## JSON 输入

所有字段必填，拒绝多余字段和重复键。

|位置|字段及类型|
|---|---|
|根对象|periods 非空对象数组，每期一条|
|周期|period_id 唯一字符串，hours 工时，hourly_floor 小时保底标准（元/小时），tickets 工票对象数组，可为空|
|工票|ticket_id 全局唯一字符串，accepted_units 验收量，task_rate 单价（元/单位）|

标识长 1 至 64 字符，允许 ASCII 字母、数字或 U+4E00 至 U+9FFF 汉字，首字符之后还允许下划线、点和短横线。区分大小写，按完整标识匹配。
四个数值字段均接受非负 JSON 数字或同形字符串，整数部分最多 30 位，小数最多 12 位，允许小数验收量。
拒绝布尔值、空白、前导加号、多余前导零、指数和非有限值。负零归零。零工时仅允许零验收量或空工票。

## 规则与边界

每票金额为验收量乘单价。每期工时只计一次，保底额为工时乘小时保底标准。
同一期先合计工票金额，再取保底额减收入与零的较大值。各期补差直接相加。

|条件|处理|
|---|---|
|收入低于保底|补足差额，WARNING / TOP_UP|
|收入等于保底|补差为零，无预警|
|收入高于保底|补差为零，超额留在本期|
|同一期或跨期重复工票|每次重复报 CRITICAL / DUPLICATE_TICKET，仅列冲突，暂停全部核算|
|重复周期或无效字段|输入错误，优先于工票冲突|

## JSON 输出

- 根对象含 policy（拟议标记）、disclaimer（辅助工具声明）、alerts（预警数组）、periods（周期数组）、totals（合计对象）。
- alerts 每项含 level、code、period_id，重复工票另含 ticket_id、first_period_id（首次出现周期），均为字符串。无预警时为空数组。
- periods 保留输入顺序及周期字段，增加 earnings（收入）、guarantee（保底额）、top_up（补差）。tickets 保留工票字段，增加 amount（金额）。
- totals 含 earnings（总收入）、top_up（总补差）、payable（总收入加总补差）。冲突时 periods 为空数组，totals 为 null。
- 数值输出均为定点字符串。输入数值去除末尾无效小数零，计算所得金额以元为单位，按 ROUND_HALF_UP 保留两位。
  判断和汇总使用未舍入值，显示金额逐项相加可能有分差，不足半分的正差额仍触发预警。

周期标识不表示日期，调用方须先核对归属、时间顺序、周期是否重叠及工时真实性。应付仅含计件收入及补差，未计算其他薪资项目或扣款。

## 资源索引

- `engine.py` 命令行入口、核算与报告
- `test_engine.py` 标准库单元测试与命令行验证
- `SKILL.md` 参数、示例和边界说明
