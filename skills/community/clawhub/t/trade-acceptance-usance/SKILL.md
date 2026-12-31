---
name: trade-acceptance-usance
display_name: "远期承兑汇票到期日核算"
version: "1.0.0"
description: "Calculate modified following maturities, daily totals and amount-weighted date shifts."
description_zh: "依据承兑日、期限、宽限天数与休业日历核算到期日，汇总同日金额并提示日期冲突。"
---
# 远期承兑汇票到期日核算

适用于复核同一币种的票据台账和兑付排期。仅作辅助核算，不构成最终审计结论。请复核票据条款及日历。

## 使用示例

在技能目录运行，Python 3.10+，仅用标准库。将下方 JSON 保存为 UTF-8 的 input.json。

```text
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "calendar": {
    "start": "2026-06-01",
    "end": "2026-06-30",
    "closed": ["2026-06-13", "2026-06-14", "2026-06-30"]
  },
  "max_delay_days": 2,
  "invoices": [
    {"id": "A", "amount": "300.00", "acceptance_date": "2026-05-14", "tenor_days": 30, "grace_days": 0},
    {"id": "B", "amount": 100, "acceptance_date": "2026-05-14", "tenor_days": 45, "grace_days": 2}
  ]
}
```

示例 A 从 6 月 13 日顺延至 15 日，B 从 6 月 30 日回退至 29 日。总额 400.00 元，加权延迟 1.25 天，两条 WARNING，严格模式返回 0。
内置演示另设拟议上限 1 天，含正常、警告和严重提示，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 使含 CRITICAL 的报告返回 2，其余有效输入返回 0。输入或参数无效时向标准错误输出提示并返回 1。

## JSON 输入

仅允许如下字段，除上限外均必填，拒绝重复键。所有日期均为 YYYY-MM-DD。

|字段|类型与约束|
|---|---|
|calendar.start / calendar.end|日历起止日期字符串，含两端，起日不得晚于止日|
|calendar.closed|区间内不重复的休业日期字符串数组，可为空。区间内其余日期均营业，周末也须自行列明|
|invoices|非空对象数组，每项含以下五个字段|
|id|唯一非空字符串，区分大小写，限英文字母、数字、下划线、连字符及 U+4E00 至 U+9FFF 汉字|
|amount|正金额（元），整数最多 60 位，须能精确到分|
|acceptance_date|承兑日期字符串|
|tenor_days / grace_days|期限和宽限天数，非负整数，名义日不得超出 9999-12-31|
|max_delay_days|可选单票顺延上限，非负整数，省略时不设上限。拟议 / PENDING_POLICY_PARAM|

数值接受 JSON 数字或普通十进制字符串，整数值允许小数部分全零，负零按零处理。天数最多为日期系统可表示的总日数 3652059。禁止布尔值、指数、非有限值、空白及控制字符。

## 规则与边界

承兑日为第 0 天，名义日等于承兑日加期限和宽限的自然日总数。总数为零时名义日等于承兑日。
仅要求日历覆盖名义日及实际查询的日期，无需覆盖计息期间。缺失覆盖直接报错。

|条件|处理|
|---|---|
|名义日营业|保持原日，无提示|
|休业且月内尚有营业日|取后续首个营业日|
|顺延将跨月|从名义日向前取最近营业日|
|调整日早于承兑日|CRITICAL / BEFORE_ACCEPTANCE，保留冲突行参与汇总，供复核|
|顺延天数 > 拟议上限|CRITICAL / DELAY_EXCEEDED|
|顺延天数 < 或 = 上限、未设上限的顺延、无冲突回退|WARNING / DATE_ROLLED|

延迟为调整日减名义日，回退为负。加权延迟等于各票金额乘延迟的总和除以总金额。金额和加权天数按 ROUND_HALF_UP 输出两位小数。

## JSON 输出

|字段|含义|
|---|---|
|title / policy / disclaimer|标题、拟议 / PENDING_POLICY_PARAM 标识、辅助工具声明，均为字符串|
|max_delay_days|整数或 null|
|invoices|按输入顺序返回原五字段，金额为字符串，天数为整数。另含 nominal_date、adjusted_date 日期字符串及有符号整数 delay_days|
|by_date|按调整日升序的对象数组，每项含 adjusted_date 日期字符串与 amount 金额字符串|
|total_amount / weighted_delay_days|总金额与金额加权延迟天数，均为字符串|
|alerts|按输入顺序的提示数组，每项含字符串 id、level、code、message，等级及代码见上表，无提示时为空数组|

## 资源索引

- `engine.py` 提供离线 CLI、演示及中文报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例和退出码。
