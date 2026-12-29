---
name: tax-loss-vintage-use
display_name: "亏损结转到期抵扣排程"
version: "1.0.0"
description: "Allocate capped annual profit to eligible loss lots by earliest expiry and track stranded losses."
description_zh: "按到期先后排程亏损抵扣，核对年度限额、失效损失和期末余额。"
---
# 亏损结转到期抵扣排程

用于多批次亏损结转的情景测算。期限、起始年口径与抵扣比例均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不构成最终审计或申报依据。期限、比例与结果须人工复核。

## 使用示例

在技能目录运行，示例输入可保存为 `input.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
有效输入默认退出 0。启用 `--strict-exit` 后有 CRITICAL 退出 2，正常或仅 WARNING 退出 0。
命令或输入无效退出 1，错误写入标准错误。内置演示含失效和末年余额，严格模式退出 2。

```json
{
  "lots": [
    {"lot_id":"A","vintage":2022,"last_usable_year":2027,"amount":"100.00"},
    {"lot_id":"B","vintage":2023,"last_usable_year":2025,"amount":"60.00"}
  ],
  "years": [
    {"year":2025,"profit":180,"cap_ratio":0.5},
    {"year":2026,"profit":70,"cap_ratio":1}
  ]
}
```

2025 年先抵 B 的 60.00，再抵 A 的 30.00。2026 年抵 A 的 70.00。合计抵扣 160.00，无预警。

## 输入契约

UTF-8 JSON 对象，允许 BOM。仅接受列出的字段，全部必填，拒绝重复键。
`lots` 和 `years` 均为 1 至 1000 条对象的数组。
数值接受普通十进制数或十进制字符串，使用 ASCII 数字，整数部分 1 至 30 位，可带负号。
字符串可含前导零，不可含空白。数值字段拒绝布尔、科学计数法（含字符串形式）及非有限数。
字段名和字符串值均不接受控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。
负零归零。年份取 1 至 9999 的整数值，
年份和比例最多 12 位小数。金额单位为元，最多两位小数。

|数组|字段|含义|
|---|---|---|
|lots|lot_id|区分大小写的唯一字符串，1 至 64 个 Unicode 字母数字、下划线、点或短横线|
|lots|vintage|批次起始年，按首个可抵扣年度填写|
|lots|last_usable_year|最后可用年，须大于等于起始年|
|lots|amount|正数，批次可用原额|
|years|year|排程年度，严格递增|
|years|profit|抵扣前利润，允许零或负数|
|years|cap_ratio|年度抵扣比例，0 至 1，含两端|

## 边界与限制

|条件|结果|
|---|---|
|重复 lot_id 或比例小于 0、大于 1|CRITICAL，DUPLICATE_LOT 或 INVALID_CAP_RATIO，暂停全部排程|
|年度小于起始年|暂不动用|
|起始年至末年，含两端|按末年、起始年、批次 ID 升序逐批抵扣，同年不同批次可共存|
|利润小于等于 0 或比例为 0|上限为零，负利润不自动新增批次|
|正利润且比例为正|年度上限为利润乘比例，用 ROUND_HALF_UP 舍入到分。每批取余额和未用上限的较小值|
|排程截至末年仍有余额|WARNING，LAST_YEAR_BALANCE，仍计入余额|
|年度大于末年且仍有余额|CRITICAL，EXPIRED_LOSS，首次观察到过期时一次计入失效|

只处理提供的年度，跳年不推算中间抵扣。未到起始年的批次计入期末余额。
不推断法定期限、适用资格或应纳税额。请使用脱敏批次编号。

## 输出契约

JSON 顶层字段如下。金额均为两位小数字符串，比例为去尾零十进制字符串，年份为整数。
Markdown 展示对应风险、汇总、年度排程与批次余额。参数冲突时保留拟议标记、复核声明、风险及暂停说明，省略汇总和排程表格。
风险提示、抵扣明细和批次余额中的批次编号均使用行内代码，渲染后仍可区分 `A` 与 `_A_`。
JSON 的 `lot_id` 和预警消息保留原始编号，不添加 Markdown 标记。

- `policy` 为拟议标记，`disclaimer` 为人工复核声明。
- `alerts[]` 包含 `level`、`code`、`message`，无预警时为空数组。
- `years[]` 含 `year`、`profit`、`cap_ratio`、上限 `cap`、抵扣 `used`、当年确认失效 `expired` 和按顺序列出的 `allocations[]`，每笔含 `lot_id`、`used`。
- `lots[]` 含 `lot_id`、`vintage`、`last_usable_year` 及以下四项金额。
- `totals` 汇总四项金额，原额 `amount` 等于已抵扣 `used` 加失效 `stranded` 加余额 `remaining`。
- 暂停排程时 `years`、`lots` 为空数组，`totals` 为 null。已失效告警保留完整排程。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库离线 CLI。
- `test_engine.py` 在同一进程内运行 unittest 边界、示例与命令行回归测试，使用内存输入，无需临时文件。
