---
name: swaption-normal-premium
display_name: "正态互换期权权利金核算"
version: "1.0.0"
description: "Calculate normal-model payer swaption premiums and reconcile reported amounts offline."
description_zh: "用正态模型核算支付固定利率一方的互换期权权利金，按分复核申报金额。"
---
# 正态互换期权权利金核算

适用于已知远期利率、执行利率、正态波动率、剩余年限和缩放年金的报价复算。
仅作辅助核算，不构成最终审计结论或交易建议。所有未确认的复核口径均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

从仓库根目录运行，Python 3.10+。以下为 `input.json` 的完整内容。

```json
{
  "forward": "0.025",
  "strike": "0.025",
  "normal_vol": "0.01",
  "expiry": 1,
  "scaled_annuity": 1000000,
  "reported_premium": "3989.42"
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例输入得到 s=0.01、d=0、cdf=0.5、payer_premium="3989.42"，无提示，返回 0。
演示含正常、内在价值、申报冲突三条记录，以上两条演示命令分别返回 2、0。

`--demo` 和 `--input 路径` 必选其一。`--format json|md` 默认 md。
常规成功返回 0，指定 `--strict-exit` 时有 CRITICAL 返回 2，仅 WARNING 仍返回 0。
输入或参数错误返回 1，错误写入标准错误流。`-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8（可带 BOM）单对象或 1 至 1000 个对象组成的数组。拒绝重复键、多余字段。
字段名和字符串值均不得含 C0、DEL 或 C1 控制字符，即使使用 JSON 转义也会拒绝。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，小数部分可选 1 至 24 位。
仅 ASCII 数字、可选前置负号和小数点，禁止多余前导零、空白、指数、非有限值和布尔值。负零归零。

|字段|约束及单位|
|---|---|
|id|单对象可省略，默认 A。数组必填，区分大小写且唯一，1 至 48 位 ASCII 字母、数字、下划线或短横线|
|forward|必填，远期利率，可负，0.025 表示 2.5%|
|strike|必填，执行利率，可负，同上|
|normal_vol|必填，非负，年化绝对正态波动率，0.01 表示每平方根年 100 个基点|
|expiry|必填，非负，剩余年数|
|scaled_annuity|必填，非负，已计入名义本金及折现的年金，按单位利率变动计价|
|reported_premium|可选，非负，申报金额与模型权利金使用同一货币单位|

## 规则与边界

利差 spread = forward − strike，s = normal_vol × √expiry。
s > 0 时 d = spread / s，φ(d) = exp(−d²/2) / √(2π)。
权利金 = scaled_annuity × [spread × Φ(d) + s × φ(d)]。
用 160 位 Decimal 计算。令 x = |d|。当 x < 24 时，以 x 为首项，后项依次乘 x²/3、x²/5 等，
最多追加 2047 项，和不再变化即停。级数和乘 φ(d) 得到 Φ(x) − 0.5，按对称性还原。
x ≥ 24 时取密度 0，负 d 取分布函数 0，正 d 取 1，按内在价值核算。
此时省略的时间价值不超过 scaled_annuity × s × φ(24)，小于 10^75 × 4 × 10^-126 = 4 × 10^-51。
利差和年金各最多有 24 位小数，内在价值与半分舍入边界若不相等，至少相差 10^-48。
恰在边界时已按 ROUND_HALF_UP 进位，故省略这部分非负时间价值不影响分位结果。
不推导曲线、波动率或年金，不计算接收方期权。

|条件|处理|
|---|---|
|波动率、年限、年金或申报金额 < 0|输入无效|
|s = 0|年金乘 max(spread, 0)，WARNING / INTRINSIC|
|s > 0 且 spread < 0、= 0、> 0|分别按负、零、正 d 计算|
|申报值按分舍入后低于或高于核算值|CRITICAL / PREMIUM_CONFLICT|
|按分相等或未申报|无金额冲突|

## JSON 输出

- 顶层 `title`、`policy`、`disclaimer` 为标题、拟议标记、辅助核算声明字符串。
- `results` 按输入顺序返回对象。每项含 `id`、五个必填输入字段、`spread`、`s`、`d`、`cdf`、`density`、`payer_premium`、`reported_premium`。
  数值为定点字符串，金额保留两位，未申报为 null。s、d、cdf、density 最多保留 36 位小数，
  s 为零时后三项为 null。非金额去除小数末尾零。输出舍入采用 ROUND_HALF_UP，展示值不回代。
- `alerts` 为数组，无提示时为空。每项含字符串 `id`、`level`、`code`、`message`，同一记录可有两种提示。

Markdown 明细表和复核提示均用行内代码显示编号，保留下划线等字符。表中 null 显示为“—”。

## 资源索引

- `engine.py` 离线核算与中文 Markdown、JSON 报告
- `test_engine.py` 数值、输入校验和命令行回归测试
