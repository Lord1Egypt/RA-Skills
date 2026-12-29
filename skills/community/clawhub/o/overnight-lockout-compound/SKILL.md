---
name: overnight-lockout-compound
display_name: "隔夜利率锁定期复利计息"
version: "1.0.0"
description: "Compound dated overnight rates with original day weights and reconcile optional reported interest."
description_zh: "按原日权重计算锁定期隔夜复利，逐笔展示取息来源，可核对申报利息。"
---
# 隔夜利率锁定期复利计息

用于锁定期试算、复核取息日与利息对账。仅作计息与对账辅助工具，不构成最终审计或结算依据。
计息参数、对账规则与输入限制均标记为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录中使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "principal": "1000000",
  "basis": 360,
  "lockout": 1,
  "observations": [
    {"date": "2026-03-05", "rate": "0.036", "days": 1},
    {"date": "2026-03-06", "rate": "0.027", "days": 3}
  ],
  "expected_interest": "400.03"
}
```

第二条沿用第一条利率，保留三天权重。乘积为 1.00040003，利息为 400.03，退出 0。
内置演示另设申报金额冲突，普通模式退出 0，严格模式退出 2。

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 仅在 CRITICAL 时令退出码变为 2。输入或参数无效时向标准错误输出提示并退出 1。
`-h` 或 `--help` 查看帮助。

## JSON 输入与边界

仅接受下列字段，拒绝重复键。数值可用 JSON 数字或十进制字符串，字符串须完整匹配
`-?[0-9]+(?:\.[0-9]+)?`。最多 40 位整数（不计前导零）、24 位小数，负零按零处理。
拒绝布尔值、非有限数以及数字或字符串中的科学记数法（e/E）。字段名和字段值中不允许
空白或控制字符（含 C0、DEL、C1），包括经 JSON 转义后解码出的字符。JSON 结构间允许标准空白。

|字段|类型与边界|
|---|---|
|principal|正数，本金|
|basis|正数，年计息基数 B|
|lockout|整数 L，0 不锁定，n−1 仅保留第一条，负数或 ≥ n 无效|
|observations|长度 n 为 1 至 10000 的对象数组|
|observations[].date|真实日历日期字符串 YYYY-MM-DD，作为唯一标识，严格递增|
|observations[].rate|小数形式的年利率，0.036 表示 3.6%，允许零及负值，锁定行也必填|
|observations[].days|正整数，原日权重|
|expected_interest|唯一可选字段，申报利息，须为 0.01 的整数倍，可负|

从 1 起编号，第 i 条取第 min(i, n−L) 条利率 r，因子为 1 + r × days / B。
实际因子 ≤ 0 拒绝。将各项 `B + r × days` 相乘作分子，以 `Bⁿ` 作分母。
在局部 Decimal 上下文中扩展指数范围并按输入调整精度，按本金 ×（因子乘积 − 1）计算利息，
用 ROUND_HALF_UP 舍入到分。仅在申报值与舍入结果不等时触发 CRITICAL。
40 位整数限制仅适用于输入。10000 条观测的乘积和利息可超过一百万位，报告以普通十进制完整输出整数部分。
缺字段、空观测、缺值均报错。日期仅用于排序和定位，日权重独立提供，不推断交易日历或整行漏报。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议标记、辅助用途声明|
|principal、basis|十进制字符串|
|lockout、n|整数，锁定条数、总条数|
|observations|逐条对象数组，date 与 source_date 为观测日和取息日字符串，days 为整数，locked 为布尔值，rate、applied_rate、factor 为原利率、适用利率、因子字符串|
|product|因子乘积字符串，与 factor 均用 ROUND_HALF_UP 舍入至 18 位小数后去掉小数末尾的零，不用于回算|
|interest、expected_interest|本金同单位的两位小数字符串，未申报时后者为 null|
|alerts|无冲突为空数组，冲突时含一个对象，level 为 CRITICAL，code 为 INTEREST_CONFLICT，message 为中文提示字符串|

## 资源索引

- `engine.py` 提供校验、计息和报告。
- `test_engine.py` 提供 unittest 回归测试。
- `SKILL.md` 说明接口、示例与边界。
