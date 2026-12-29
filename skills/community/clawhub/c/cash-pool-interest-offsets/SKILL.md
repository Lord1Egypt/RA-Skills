---
name: cash-pool-interest-offsets
display_name: "资金池虚拟抵息分摊"
version: "1.0.0"
description: "Price signed daily balances and allocate notional pooling savings by offset principal."
description_zh: "按日比较单户与资金池净利息，按两侧抵销本金分配节省或损失，提示缺报与零基数。"
---
# 资金池虚拟抵息分摊

适用于同币种、多账户日终余额的虚拟抵息试算。仅作辅助测算，不构成最终审计结论或结算指令。
利率、基数、参数边界和分摊规则均为拟议 / PENDING_POLICY_PARAM，使用前需核对约定。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。将下列 JSON 保存为 UTF-8 的 input.json。

~~~json
{
  "debit_rate": "0.054",
  "credit_rate": "0.018",
  "day_basis": 360,
  "accounts": [
    {"id": "A", "balances": [{"date": "2026-01-01", "balance": 60000}]},
    {"id": "B", "balances": [{"date": "2026-01-01", "balance": 40000}]},
    {"id": "C", "balances": [{"date": "2026-01-01", "balance": -80000}]}
  ]
}
~~~

~~~text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
~~~

示例单户利息合计 -7.00 元，池利息 1.00 元，节省 8.00 元，A、B、C 分得 2.40、1.60、4.00 元。
内置演示另含次日 B 缺报，严格模式返回 2。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。`-h` 或 `--help` 查看帮助。
- 正常或仅 WARNING 返回 0。CRITICAL 仅在启用 `--strict-exit` 时返回 2，否则返回 0。参数、文件或输入无效返回 1。

## 输入

所有字段必填，拒绝重复键及额外字段。数值可用普通 JSON 数字或十进制字符串，整数部分最多 30 位，
小数部分最多 12 位，可有前置负号。拒绝布尔值、指数、非有限值、空白和加号。负零归零。

|路径|含义与边界|
|---|---|
|debit_rate / credit_rate|借款 / 存款年率，均为 0 至 1 的小数，含端点，0.01 表示 1%|
|day_basis|非负整数天数，允许 360.0 等整数值|
|accounts|非空账户对象数组|
|accounts[].id|区分大小写且唯一，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|accounts[].balances|非空日记录对象数组，日期严格递增|
|balances[].date|有效公历日期 YYYY-MM-DD|
|balances[].balance|有符号余额（元），须为整分，可有多余尾零|

## 规则与边界

|条件|处理|
|---|---|
|余额或池净额小于、等于、大于零|分别按借款年率、零、存款年率计息；利息为有符号本金乘年率除以基数|
|基数小于、等于、大于零|分别为无效、ZERO_BASIS（CRITICAL，全部暂停）、正常计息|
|任一账户在日期并集中缺报|UNMATCHED_DATE（CRITICAL），列出缺报账户并跳过该日，其他完整日可算|
|无正余额或无负余额|抵销本金和节省均为零|
|有抵销且借款年率低于、等于、高于存款年率|舍入前分别为损失（NEGATIVE_SAVINGS，WARNING）、零、节省|

1. 每日单侧抵销本金取正余额合计与负余额绝对值合计的较小值。每日节省为池利息减单户利息之和。
   利息、利息合计及差额各自从未舍入值按 ROUND_HALF_UP 保留两位，展示值相减或相加可能有分差。
2. 两侧抵销本金相等，已舍入的每日节省各分一半，正余额侧先按 ROUND_HALF_UP 到分，负余额侧取剩余。损失同法带负号。
3. 各侧按余额绝对值占本侧比例分别分配抵销本金和节省，权重使用未舍入比例。
   以绝对值取整分后，余分按余数降序逐户补一分，同余按 id 码点升序，最后恢复符号。零余额不参与。
4. 仅累计已核算日的分位节省。只处理输入日期，不推断全体缺失日，不补余额，不计复利、费用或税费。

## JSON 输出

金额为两位小数字符串，收息为正、付息为负。日期升序，账户按 id 升序。

- 根对象含 title、policy、disclaimer（标题、拟议标记、声明），debit_rate、credit_rate（小数字符串），day_basis（整数），
  total_savings（已核算日节省总额，无可算日为 null），days、alerts（数组）。
- days[] 含 date、pool_balance（池净额）、offset_principal（单侧抵销本金）、standalone_interest（单户利息合计）、
  pool_interest（池利息）、savings（节省）、accounts（数组）。
- days[].accounts[] 含 id、balance、interest（单户利息）、offset_principal（本户抵销本金）、allocation（分摊节省）。
- alerts[] 含 level、code、message（字符串），除 ZERO_BASIS 外含 date，仅 UNMATCHED_DATE 含 missing_ids（标识数组）。

## 资源索引

- `engine.py` 离线命令行引擎及脱敏演示
- `test_engine.py` 边界、分摊和命令行回归测试
- `SKILL.md` 参数与核算说明
