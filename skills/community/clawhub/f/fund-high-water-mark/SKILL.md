---
name: fund-high-water-mark
display_name: "基金高水位业绩报酬计提与结算"
version: "1.0.0"
description: "Calculate series-level performance fees and reconcile reported payables."
description_zh: "按系列测算高水位业绩报酬、应付额和结转高水位，核对申报应付金额。"
---
# 基金高水位业绩报酬计提与结算

适用于单个估值时点的系列计提、结算与申报复核。仅为辅助测算工具，不构成最终审计结论或付款指令。
高水位、费率、结算条件及舍入口径均为拟议 / PENDING_POLICY_PARAM，须按适用合同复核。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 input.json 可复算示例。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "series": [
    {"series_id":"A","units":10000,"opening_mark":"1.1","pre_fee_nav":1.25,"fee_rate":"0.2","crystallize":true,"reported_payable":300},
    {"series_id":"B","units":"5000.00","opening_mark":1,"pre_fee_nav":"1.08","fee_rate":0.2,"crystallize":false}
  ]
}
```

示例 A 单位费用 0.03，期末高水位 1.22。B 单位费用 0.016，期末高水位仍为 1。
合计计提 380.00 元，应付 300.00 元，未结算 80.00 元，无冲突，退出 0。
内置演示另给 B 申报应付 80 元并加入回撤系列 C，严格模式退出 2。

`--demo` 与 `--input <path.json>` 必选其一，`--input -` 从标准输入读取 UTF-8 JSON，允许 BOM。
`--format json|md` 默认 md。正常或仅警告退出 0，输入或参数错误退出 1。
出现 CRITICAL 时仍输出报告，带 `--strict-exit` 退出 2，否则退出 0。`-h` 或 `--help` 显示帮助。

## 输入

顶层对象仅含 series 数组，1 至 10000 条。禁止重复键、多余字段和空值。使用脱敏标识。
数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 40 位，可带 1 至 24 位小数，使用半角数字。
不接受布尔数值、空白、加号、指数及非有限值。负零按零处理。

|系列字段|约束|
|---|---|
|series_id|必填，1 至 64 个 Unicode 字母数字、下划线、点或短横线，区分大小写，不能重复|
|units|必填，正份额，允许小数|
|opening_mark|必填，非负期初单位高水位|
|pre_fee_nav|必填，非负费前单位净值|
|fee_rate|必填，闭区间 [0,1] 的比例，0.2 表示 20%|
|crystallize|必填，布尔值 true 表示本期结算|
|reported_payable|可选，非负申报应付金额，须为整分|

## 规则与边界

|条件|处理|
|---|---|
|费前净值低于或等于期初高水位|正超额及费用均为零，高水位不降|
|费前净值高于期初高水位|正超额为差额，单位费用为正超额乘费率|
|费率为 0 或 1|分别不收费或收取全部正超额|
|未结算|应付为零，期末沿用期初高水位|
|结算|应付等于计提，期末取期初高水位与费后净值的较大值|
|申报应付低于或高于应付|CRITICAL / PAYABLE_CONFLICT，保留测算结果|
|申报相等或未提供|无告警，未提供时跳过核对|

费后净值为费前净值减单位费用。单位值不提前舍入。单位费用乘份额后逐系列按 ROUND_HALF_UP
舍入到分，再汇总。计提包含应付。各系列独立，不跨期追溯已提费用，不处理申赎、税费或汇率。

## JSON 输出

- skill_id 固定为 327_fund_high_water_mark，policy 为拟议 / PENDING_POLICY_PARAM，disclaimer 为辅助工具声明。
- series 按输入顺序返回全部输入字段。reported_payable 缺省时输出 null。
  每项增加 unit_excess（正超额）、unit_fee（单位费用）、post_fee_nav（费后净值）、
  closing_mark（期末高水位）、accrued_fee（计提）、payable_fee（应付）。
- total_accrued 为计提合计，total_payable 为应付合计，total_uncrystallized 为二者之差。
- alerts 为数组，每项含 level、code、series_id、message，无冲突为空数组。
- 数值均为普通十进制字符串。金额以元表示并固定两位小数，其余数值去掉多余小数零。crystallize 保持布尔类型。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 和脱敏演示。
- `test_engine.py` 提供 unittest 边界、输入和命令行测试。
