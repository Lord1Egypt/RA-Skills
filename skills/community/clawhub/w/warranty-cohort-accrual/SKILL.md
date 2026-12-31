---
name: warranty-cohort-accrual
display_name: "质保批次预计负债滚算"
version: "1.0.0"
description: "Estimate remaining warranty costs by sales cohort and reconcile expense and releases."
description_zh: "按销售批次汇总未来维修成本，滚算本期费用并核对期末余额。"
---
# 质保批次预计负债滚算

适用于期末质保成本测算、转回复核和账面核对。仅作辅助测算，不构成最终审计结论或入账依据。
输入假设和核对口径均为拟议 / PENDING_POLICY_PARAM。请使用脱敏批次代号，统一期间和币种（元）。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 `input.json` 后可执行第三条命令。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "opening_provision": "400",
  "paid_claims": 100,
  "reported_closing": 360,
  "cohorts": [
    {
      "id": "A",
      "units": 100,
      "elapsed_age": 1,
      "warranty_ages": 2,
      "ages": [
        {"age": 1, "claims_per_unit": "0.08", "repair_cost": 100},
        {"age": 2, "claims_per_unit": "0.03", "repair_cost": 120}
      ]
    }
  ]
}
```

仅第 2 期计入，期末 360.00，本期净费用和计提均为 60.00，转回 0.00，无预警。
内置演示另含批次 B，期末合计 540.00，账面 600.00，转回 160.00，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认为 md。
Markdown 表格用行内代码显示批次 ID，保留 `__A__` 等代号中的下划线。JSON 中的 ID 保持原值。
有效输入默认返回 0，加 `--strict-exit` 时仅 CRITICAL 返回 2，正常或仅 WARNING 返回 0。
参数错误、文件不可读或输入无效返回 1，错误写入标准错误。

## JSON 输入

UTF-8（允许 BOM）。除注明可选外均必填，拒绝重复键及未知字段。键名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。
数值用非负普通十进制 JSON 数字或字符串，整数、小数部分各最多 40 位，允许负零。
字符串仅允许可选负号、ASCII 数字和可选的小数部分。拒绝布尔值、指数、非有限值和空白。
整数允许小数部分全零。

|层级|字段|含义|
|---|---|---|
|根对象|opening_provision, paid_claims|全部批次的期初预计负债、本期已赔金额|
|根对象|reported_closing|可选，账面期末余额，仅供核对|
|根对象|cohorts|非空批次数组|
|批次|id|唯一字符串，区分大小写，1 至 64 个汉字（U+4E00 至 U+9FFF）、英文字母、数字、短横线或下划线|
|批次|units, warranty_ages|销售件数、质保总期数，均为正整数|
|批次|elapsed_age|已过完整期数，整数，范围 0 至 warranty_ages，到期后填总期数|
|批次|ages|全期龄数组，含已过期龄，缺失、重复、逆序或越界均拒绝|
|期龄|age|从 1 到 warranty_ages 连续递增的整数|
|期龄|claims_per_unit, repair_cost|该期每件预计索赔次数（可超过 1）、每次维修成本|

## 规则与边界

|条件|结果|
|---|---|
|age 小于或等于 elapsed_age|校验但剔除|
|age 大于 elapsed_age|期龄预计负债 = units × claims_per_unit × repair_cost|
|净费用大于、等于、小于零|分别为计提、无变动、转回。负值触发 WARNING / RELEASE|
|账面期末按分低于或高于测算值|CRITICAL / CLOSING_CONFLICT|
|账面期末按分相等或未提供|无冲突|

期末为各批次未来期龄预计负债之和。本期净费用 = 测算期末 + 本期已赔 − 期初。
按全部批次净额拆分计提与转回。用未舍入金额判断转回，输出独立按 ROUND_HALF_UP 舍入到分，
明细与总额可能有尾差。不推断缺失参数，不考虑折现、部分期间或其他调整。

## JSON 输出

- 根对象含 title（标题）、policy（拟议标记）、disclaimer（辅助声明），均为字符串。
- opening_provision、paid_claims、closing_provision、reported_closing 分别为期初、已赔、测算期末、账面期末（未填为 null）。
- current_expense 为带符号净费用，accrual 为正向计提，release 为转回的非负金额。所有金额为两位小数字符串。
- cohorts 按输入顺序列出 id、units、elapsed_age、warranty_ages、closing_provision 和 future。件数和期数为 JSON 整数。
- future 为未来期龄数组，每项含 age（整数）及 provision（金额），到期为空数组。
- alerts 为预警数组，每项含 level、code、message 三个字符串，无预警为空数组。

## 资源索引

- `engine.py` 离线 CLI 和内置演示。
- `test_engine.py` 边界、滚算与命令行回归测试，直接在测试进程内调用 CLI 入口。
