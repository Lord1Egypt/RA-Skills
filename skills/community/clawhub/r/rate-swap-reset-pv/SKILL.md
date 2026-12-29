---
name: rate-swap-reset-pv
display_name: "利率互换重置估值"
version: "1.0.0"
description: "Value signed swap coupons using historical fixings and separate projection and discount curves."
description_zh: "按重置日选择定盘或预测利率，按付款日折现，核对互换双腿及净现值。"
---
# 利率互换重置估值

仅供辅助测算，不构成最终估值或审计结论。未确认的政策参数均为拟议 / PENDING_POLICY_PARAM。本工具不设市场风险阈值。

## 使用示例

在仓库根目录运行，外部输入示例保存为 input.json。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
默认输出报告并返回 0，包括有告警的情况。文件、参数或输入错误返回 1 并写入标准错误。启用 `--strict-exit` 时有 CRITICAL 返回 2，仍输出报告。演示中 A 缺定盘，B 使用定盘，C 使用预测。

```json
{
  "as_of": "2026-04-01",
  "side": "pay_fixed",
  "fixed_rate": "0.03",
  "fixings": {"2026-04-01": "0.032"},
  "projection": {"2026-07-01": "0.9898", "2026-10-01": "0.98"},
  "discount": {"2026-07-02": "0.99", "2026-10-02": "0.97"},
  "periods": [
    {"id":"B","reset":"2026-04-01","end":"2026-07-01","pay":"2026-07-02","notional":1000000,"accrual":0.25},
    {"id":"C","reset":"2026-07-01","end":"2026-10-01","pay":"2026-10-02","notional":1000000,"accrual":0.25}
  ]
}
```

示例浮动利率依次为 0.03200000、0.04000000。固定腿现值 -14700.00，浮动腿现值 17620.00，净现值 2920.00。

## JSON 输入

输入为 UTF-8 JSON 对象，可带 BOM。以下字段全部必填，拒绝多余字段和重复键。日期采用 YYYY-MM-DD。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 36 位，如有小数则为 1 至 24 位，可带负号。
两种写法均拒绝科学计数法和非有限值，不接受布尔值。键名和字符串值不得包含空白或控制字符（含 C0、DEL、C1），JSON 结构间允许标准空白。利率使用小数，可为负。金额使用同一币种。

|字段|含义与约束|
|---|---|
|as_of|估值日|
|side|pay_fixed 付固定收浮动，receive_fixed 收固定付浮动|
|fixed_rate|固定年利率|
|fixings|重置日到定盘年利率的对象，日期不得晚于估值日|
|projection|重置日、期末日到预测因子的对象，禁止负值|
|discount|付款日到正折现因子的对象|
|periods|非空期次数组，三张日期映射均可为空对象|
|periods[].id|唯一，1 至 64 位 ASCII 字母、数字、下划线或短横线|
|periods[].reset / end / pay|重置日兼期初 < 期末 ≤ 付款日，下一期起点 ≥ 上期末，付款日非递减|
|periods[].notional / accrual|正名义本金 N、非负计息年分数 a，双腿共用|

## 规则与边界

|条件|处理|
|---|---|
|pay < as_of|校验后跳过，无需行情；全部已付时合计为 0|
|pay = as_of 或更晚|计入，按 pay 精确取折现因子，缺失报 MISSING_DISCOUNT|
|reset ≤ as_of|只取当日定盘，缺失报 MISSING_FIXING|
|reset > as_of|浮动利率为 (P(reset) / P(end) − 1) / a，缺点报 MISSING_PROJECTION，所用任一因子为零报 ZERO_PROJECTION|
|a < 0 / = 0 / > 0|输入错误 / 未付期报 ZERO_ACCRUAL / 正常计算|

收固定时 s 为 1，付固定时为 −1。固定息为 s × N × fixed_rate × a，浮动息为 −s × N × 浮动利率 × a。
各息乘付款日折现因子得到现值，双腿相加得到净现值。输入和有限小数乘加使用 Decimal，工作精度 320 位。预测利率的商、浮动息、浮动现值及其跨期合计和净现值用 Fraction 保留精确分数。明细、腿合计、净现值各自仅在展示时舍入。

例如付固定时，三期浮动现值各为 1/3，浮动腿合计为 1，固定腿合计为 −0.995。净现值 0.005 显示为 `0.01`，反向收固定显示为 `-0.01`。直接相加已显示的腿合计可能与净现值不同。

不插值、不推算日历或年分数，不处理本金交换、利差、不同腿日程或应计扣减。

## JSON 输出

- title、policy、disclaimer 为标题、参数状态、辅助用途声明。as_of、side 沿用输入。
- periods 为未付期数组。每项含 id、reset、end、pay、source（fixing 或 projection）、floating_rate、fixed_coupon、floating_coupon、fixed_pv、floating_pv。无法计算的值为 null。
- alerts 为数组，每项含 level（CRITICAL）、id、code（见边界表）、message（中文说明）。
- 顶层 fixed_pv、floating_pv、net_pv 为双腿及净现值。有任何告警时三项均为 null。
- 利率与金额分别按 8 位和 2 位小数 ROUND_HALF_UP 输出为字符串，舍入为零统一写成 "0"。

## Markdown 输出

现金流表和告警列表中的期次 ID 均用行内代码显示，保留 `_B_` 与 `B` 的区别。表中无法计算的值显示为 `—`。有告警时列出告警并暂停汇总，否则列出双腿及净现值。

## 资源索引

- engine.py 提供标准库 CLI 和内置示例。
- test_engine.py 提供 unittest 回归测试，含本文 JSON 示例。
