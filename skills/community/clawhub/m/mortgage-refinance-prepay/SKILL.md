---
name: mortgage-refinance-prepay
display_name: "房贷提前还款与转贷回本测算"
version: "1.0.0"
description: "Compare fixed-rate mortgage schedules, discounted savings and sustained break-even offline."
description_zh: "比较提前还款缩期、降月供和转贷方案，按共同观察期核算本金差与折现节省。"
---
# 房贷提前还款与转贷回本测算

适用于家庭持有期比较。仅作辅助测算，不构成最终审计或贷款建议，须由专业人员复核。
所有规则、阈值及未确认的合同参数均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录运行，Python 3.10+，仅使用标准库。将下方 JSON 保存为 `case.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。可选 `--format json|md`，默认 md。
正常退出 0，输入或参数无效时向标准错误输出 `[ERROR]` 提示，不生成报告，退出 1。
启用 `--strict-exit` 时任一 CRITICAL 退出 2，仅 WARNING 仍退出 0。输入无效仍退出 1。
演示包含 CRITICAL，上述两条演示命令依次退出 2 和 0。

```json
{
  "principal": 1000,
  "annual_rate_pct": 12,
  "term_months": 2,
  "horizon_months": 2,
  "opportunity_pct": 0,
  "plans": [
    {
      "id": "A",
      "annual_rate_pct": 0,
      "term_months": 2,
      "switching_fee": 11,
      "prepayments": [{"month": 0, "amount": 200, "mode": "payment"}]
    }
  ]
}
```

示例中原贷两期利息分别为 10.00 和 5.02 元。方案 A 月供 400.00 元，
第 1 月折现节省 -1.00 元，第 2 月为 4.02 元，持续回本月为 2。

## 输入约定

UTF-8 JSON 对象，允许 BOM。以下字段全部必填，拒绝重复键、额外字段。
字段名与字符串值禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后解码出的控制字符同样拒绝。
数值可用 JSON 数字或同形字符串，最长 64 字符，两种写法均禁止科学计数法（e 或 E）、布尔、非有限值、空白及多余前导零。
金额为元，0 至 10^15，最多 2 位小数。年率以百分数表示，0 至 100，最多 6 位小数。
月份为整数，允许最多 6 位全零小数。负零归零。

|位置|字段|约束与含义|
|---|---|---|
|根|principal|原贷剩余本金，须大于零|
|根与每个方案|annual_rate_pct、term_months|各自固定名义年率、剩余期限 1 至 600 月|
|根|horizon_months、opportunity_pct|共同观察期 1 至 600 月、名义年机会成本率|
|根|plans|1 至 20 个方案的数组|
|方案|id|1 至 40 个 ASCII 字母、数字、下划线、短横线或汉字（一至龥），区分大小写且唯一|
|方案|switching_fee|第 0 月一次性现金费用，含自行汇总的手续费或违约金|
|方案|prepayments|提前还款事件数组，允许为空|
|事件|month、amount|月序从 0 开始，严格递增且小于方案期限，正金额不得超过当时余额|
|事件|mode|term 保持月供缩期，payment 保持当前到期月降月供|

## 计算与边界

- 各方案第 0 月以原贷余额起算。仅提前还款时填原贷年率和期限。转贷从第 0 月生效，不将费用滚入本金。
- 月率 r = 年率百分数 / 1200。令 a/b = 1+r 为最简分数，n 为剩余月数。
  非零利率等额本息月供为 本金 × (a−b) × a^n / [b × (a^n−b^n)]，零息时均摊本金。
- 第 0 月无常规还款。以后每月先按期初余额计息并还款，再扣提前款。缩期后再次降月供沿用缩短后的到期月。
  月供、月息分别按分四舍五入，常规本金为月供减利息，最低零，最高为余额，末期清偿全部尾差。极小金额可能提前清零或集中在末期偿清。
  提前款等于当期常规还款后的余额可结清，超过余额即输入无效。例如本金 40090 元、年率 5.4%、两期，月供 20180.405 元取 20180.41 元。
  首月利息 180.41 元，常规本金 20000.00 元，提前还款 20090.00 元可结清，20090.01 元则退出 1。
- 第 t 月折现节省为自第 0 月至 t 的原贷与方案还款差逐月折现之和，减切换费，再加第 t 月两者剩余本金差的现值。
  还款包含常规本金、利息及提前款。第 m 月折现除数为 (1 + 机会成本率 / 1200)^m。余额差只计一次。
  折现时将累计还款差、切换费和当月余额差通分后一次舍入，已舍入的节省不参与下月累计。
- Decimal 基础精度为 64 位，非零利率月供和折现分别按剩余月数和观察期每月增设 10 位，精确保留分子、分母。
  取商时向零截取至厘，再按 ROUND_HALF_UP 取到分，恰好半分时向远离零的方向舍入，−0.005 元计为 −0.01 元。
- 预警与回本均按取到分后的数值判断。持续回本月从 1 起，取直到观察期末均非负的最早月份，期内无解为 null。

例如本金 189 元，原贷年率 12%、剩余 360 期，转为零息 240 期，无提前款，切换费 1.88 元，年机会成本率 9.6%。
观察 1 个月时，还款差为 1.94 − 0.79 元，余额差为 188.95 − 188.21 元。
折现节省为 (1.15 + 0.74) / 1.008 − 1.88 = −0.005 元，报告为 −0.01 元，触发 CRITICAL / NET_LOSS，持续回本月为 null。

|期末折现节省|预警|严格退出码（单方案）|
|---|---|---|
|小于 0|CRITICAL / NET_LOSS|2|
|等于 0|WARNING / EVEN|0|
|大于 0|无|0|

## 输出约定

JSON 金额为两位小数字符串，月份为整数，机会成本率为十进制字符串。Markdown 展示相同口径的汇总和逐月明细。
Markdown 的风险提示、比较表与明细标题均用行内代码原样展示方案 ID，保留下划线。JSON 的 ID 不加格式标记。

- 根对象含 title、policy、disclaimer、horizon_months、opportunity_pct、baseline（原贷月表）、baseline_horizon_balance（原贷观察期末余额）、plans（方案数组）、alerts（预警数组）。
- 方案含 id、switching_fee、schedule（月表）、horizon_balance（观察期末余额）、discounted_savings（期末折现节省）、break_even_month（持续回本月或 null）。
- 月表数组覆盖第 0 月至各自原定期限与观察期较大者。每行含 month、principal（常规本金）、interest、prepayment、balance（还款后余额）。结清后的月份还款各项及余额均为零。
  方案行从第 0 月到观察期末均含 discounted_savings，提前结清后仍与原贷比较。观察期后的行省略该字段，Markdown 用“—”表示。
- 预警项含 id、level、code、message。无预警时数组为空。

不预测未来利率，不模拟按日计息、税费变化或审批结果。观察期后的亏损不影响期内回本判断。

## 资源索引

- `engine.py` 提供离线命令行及脱敏演示。
- `test_engine.py` 提供边界、现金流、示例与命令行测试。
