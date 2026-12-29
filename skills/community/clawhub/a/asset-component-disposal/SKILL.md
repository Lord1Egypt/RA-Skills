---
name: asset-component-disposal
display_name: "固定资产部件替换终止确认"
version: "1.0.0"
description: "Compute capped straight-line depreciation, disposal gains and next-month expenses after component replacement."
description_zh: "用于部件退役、更新及月末复核，核对账面价值、处置损益与替换后下月折旧。"
---
# 固定资产部件替换终止确认

仅作辅助测算，须人工复核，不构成最终审计结论。参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录用 Python 3.10+ 执行。将下方 JSON 保存为 UTF-8 的 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--input <路径>` 与 `--demo` 必选其一。可选 `--format json|md`，默认 md。用 `-h` 或 `--help` 查看帮助。
正常和仅 WARNING 返回 0。CRITICAL 默认返回 0，加 `--strict-exit` 返回 2，仍输出报告。演示包含两级提示。
参数或输入无效返回 1，错误写入标准错误。

```json
{
  "components": [
    {"id":"A","cost":"12000.00","residual":600,"useful_months":60,"elapsed_months":36},
    {"id":"B","cost":8000,"residual":400,"useful_months":96,"elapsed_months":24}
  ],
  "retirements": [{"id":"A","proceeds":4800}],
  "replacements": [{"id":"C","cost":15000,"residual":600,"useful_months":60}]
}
```

A 累计折旧 6840.00 元，转出 5160.00 元，损益 -360.00 元。B 保留，C 新增。
替换后账面价值 21100.00 元，下月折旧由 269.17 元调整为 319.17 元。

## JSON 输入

所有字段必填，拒绝重复键和多余字段。根对象含三个对象数组。字段名和字符串值均禁止包含
C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义的字符。

|数组|行字段|约束|
|---|---|---|
|components|id, cost, residual, useful_months, elapsed_months|非空，原部件|
|retirements|id, proceeds|可空，每个原编号只能退役一次|
|replacements|id, cost, residual, useful_months|可空，新编号与所有原编号互斥，已用月数为 0|

- id 为 1 至 64 位字符串，限英文字母、ASCII 数字、下划线、短横线、汉字 U+4E00 至 U+9FFF，区分大小写。原件和新增件各自不得重号。
- 其余值接受 JSON 数字或同形字符串，非负普通十进制，整数部分最多 24 位，无多余前导零。两种形式均拒绝科学计数法。拒绝布尔值、非有限值、数字字符串中的空白和正号。负零归零。
- cost 成本须为正，residual 预计残值和 proceeds 处置收入可为零，单位元，最多两位小数。
- useful_months 寿命为正整数，elapsed_months 已用月数为非负整数，最大 999999999，允许最多 12 位全零小数。

## 计算与边界

按同一月末整件转出和新增，下月开始计提新件折旧。累计折旧为
（成本 − 残值）× min(已用月数, 寿命) ÷ 寿命，Decimal 按 ROUND_HALF_UP 到分。
下月费用取已用月数加一前后两次累计折旧之差，各件分别算后求和。账面价值为成本减累计折旧。

每件先校验残值。残值超过成本时，即使已用月数也超过寿命，该件只报 `EXCESS_RESIDUAL`，
跳过寿命检查，明细和汇总均排除该件及关联处置收入。仅残值小于或等于成本的部件才检查 `OVER_LIFE`。

|条件|处理|
|---|---|
|残值小于 / 等于 / 大于成本|正常 / 无折旧 / CRITICAL EXCESS_RESIDUAL，排除该件及相关处置|
|残值校验通过，已用月数小于 / 等于 / 大于寿命|正常计提 / 已足额且下月为零 / 同样封顶并提示 WARNING OVER_LIFE|
|退役编号不在原清单|CRITICAL UNKNOWN_COMPONENT，排除该笔收入及处置|
|收入小于 / 等于 / 大于转出账面价值|损失 / 持平 / 收益，均不单独报警|

## JSON 输出

金额均为两位小数字符串，月数为 JSON 整数。顶层字段如下。

- title 标题、policy 参数标记、disclaimer 复核声明、partial 布尔值（有 CRITICAL 为 true，全部结果仅含有效记录）。
- alerts 数组，每项含 level、code（见边界表）、id 和 message 中文说明。
- details 数组，先原件后新增，各按输入顺序。含 id、action（kept 保留、retired 转出、added 新增）、
  cost、residual、useful_months、elapsed_months、used_months（封顶月数）、accumulated（累计折旧）、
  carrying（处理时账面价值）、proceeds、gain（收入减账面价值）、monthly_after（调整后下月费用，转出件为零）。
  非转出件的 proceeds 和 gain 均为 null。
- totals 对象含 opening_carrying（替换前）、removed_carrying（转出）、added_cost（新增）、
  closing_carrying（替换前减转出加新增）、proceeds（收入合计）、gain（损益合计）、
  monthly_before 和 monthly_after（替换前后预计下月折旧）。

仅按输入测算，不判定资本化资格，不含减值、税费、清理费、部分处置或历史估计变更。请人工核实台账及适用政策。

## 资源索引

- `engine.py` 包含命令行入口、示例数据、计算及报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例与退出码。
