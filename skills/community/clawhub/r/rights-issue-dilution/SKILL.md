---
name: rights-issue-dilution
display_name: "配股除权与权利价值核算"
version: "1.0.0"
description: "Compute theoretical ex-rights prices, whole subscriptions and fractional rights using Decimal."
description_zh: "根据含权价、认购价、股本与持仓核算理论除权价及配股权利价值。"
---
# 配股除权与权利价值核算

适用于配股方案试算、持仓核对。仅供辅助测算，不构成最终审计结论或投资建议。
假设足额认购，同一币种（元），不含费用、税款、市场波动、权利时间价值或实际零碎结算规则。
未确认政策统一标记为拟议 / PENDING_POLICY_PARAM，无可配置政策阈值。

## 使用示例

在仓库根目录运行。将下方 JSON 作为 input.json，或用 `--input -` 从标准输入读取 UTF-8 JSON。

```sh
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 和 `--input` 必选其一。`--format` 可选 json（默认）或 md。
正常或仅 WARN 返回 0。CRITICAL 默认返回 0，加 `--strict-exit` 返回 2（演示包含负持仓）。
输入或参数错误返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。

```json
{
  "old_shares": 1000,
  "offered_shares": 300,
  "cum_price": "12.50",
  "subscription_price": 6,
  "holdings": [{"id": "A", "shares": 17}]
}
```

本例理论除权价 11.000000 元，每旧股可配 0.3 股，17 股拆为 5 整股与 0.1 股零碎权利，
对应价值 25.00 元与 0.50 元，合计 25.50 元，无预警。

## 输入与边界

所有字段必填，禁止多余字段或重复键。数值可用 JSON 数字或十进制字符串，
可带负号，整数部分 1 至 24 位，可选小数部分 1 至 12 位，仅 ASCII 数字。
JSON 数字和数值字符串均不接受科学计数法，禁止布尔值和非有限数。
数值字符串和编号中禁止空白及控制字符（含 C0、DEL、C1）。负零按零处理。

|字段或条件|规则|
|---|---|
|old_shares 旧股 O、offered_shares 配股 N|非负整数股，N 为零允许，O 为零触发 CRITICAL ZERO_OLD，暂停全部测算，仍检查溢价和负持仓|
|cum_price 含权价 C、subscription_price 认购价 S|非负元/股。仅当 N > 0 且 S > C 时触发 WARN PREMIUM，直接比较未舍入的输入价格，O 为零时也适用|
|holdings|非空数组，每项仅含 id 和 shares，代表互不重叠持仓|
|id|唯一且区分大小写，1 至 64 个基本汉字（U+4E00 至 U+9FFF）、ASCII 字母、数字、下划线或短横线|
|shares 持仓 H|整数股，负数触发 CRITICAL NEGATIVE_HOLDING 并暂停该行，零股允许|
|正持仓合计|O > 0 时超过 O 触发 CRITICAL OVER_TOTAL，暂停所有持仓计算，等于或小于 O 允许|

## 输出与公式

JSON 根对象含 title、policy、disclaimer（字符串），old_shares、offered_shares、cum_price、
subscription_price（输入数值回显），以及以下字段。全部输出数值为十进制字符串，整数股无小数。
输入价格以普通十进制回显，去掉多余的整数前导零，非零价格保留输入小数位数，零统一显示为 `0`。
例如上例的含权价和认购价分别显示为 `12.50` 和 `6`。
仅计算结果采用固定小数位数，理论除权价、每新股价差和每旧股权利价值保留 6 位，
比例和零碎股保留 24 位，金额保留 2 位。使用 Decimal，按 ROUND_HALF_UP 独立舍入，
分项之和可能与合计有尾差。

- alerts 为数组，每项有 level（WARN 或 CRITICAL）、code、message 和 id（全局为 null）。
- issue 为发行测算对象，O 为零时为 null。market_value = O × C，proceeds = N × S，
  post_price = (O × C + N × S) / (O + N)，entitlement_per_share = N / O。
  spread = post_price − S，保留负价差。令 V = max(0, spread)，right_per_share = V × N / O。
- holdings 按输入顺序返回 id、shares、allocation。暂停行的 allocation 为 null。
  否则 whole 和 fractional 分别为 H × N / O 的整数部分和余数除以 O。
  whole_value、fractional_value、total_value 分别为整股数、零碎股数、全部应配股数乘 V，
  均使用未舍入值。Markdown 展示风险提示、除权测算与持仓明细，风险列表和明细表中的持仓编号均用行内代码显示。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI。
- `test_engine.py` 覆盖计算、校验、文档样例和 CLI 退出码。
