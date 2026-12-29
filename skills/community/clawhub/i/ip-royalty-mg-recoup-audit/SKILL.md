---
name: ip-royalty-mg-recoup-audit
display_name: "知识产权/版权/特许经营阶梯版税、最低保底金（MG）冲抵回本与分成对账审计器"
version: "1.0.0"
description: "Recompute marginal royalties, reconcile reported earnings and track quarterly pooled recoupment and withholding."
description_zh: "复核授权净销售额、阶梯版税、预付款与保底冲抵、季度补足及少报风险。"
---
# 授权版税对账

适用于版权出版、内容授权、特许经营及软件 OEM 季报，不处理内部销售提成。
仅为辅助对账工具，不构成最终审计结论。费率、阈值、冲抵顺序、补足和审计费用承担条件均为**拟议 / PENDING_POLICY_PARAM**，须核对合同。

## 使用示例

在技能目录运行，Python 3.10+，仅依赖标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input statement.json --format json --strict-exit
python -X utf8 engine.py --input - --format md < statement.json
```

`--demo` 与 `--input` 必选其一。输入为 UTF-8 JSON 文件（可带 BOM），路径 `-` 从标准输入读取，重定向示例适用于支持 < 的 shell。
`--format json|md` 默认 json。正常退出 0，指定 `--strict-exit` 且存在 CRITICAL 时退出 2，输入或参数无效退出 1。演示含严重风险。

以下为 statement.json 示例。

```json
{
  "withholding_pct": 10,
  "tolerance_pct": 5,
  "pools": [{"id":"P","advance":20,"mg":10,"quarterly_mg":100}],
  "streams": [{
    "id":"A","pool":"P","territory":"R","channel":"Digital",
    "basis":"revenue","cap_pct":10,"allowed":["returns","vat"],
    "tiers":[{"up_to":1000,"rate":10},{"up_to":null,"rate":15}]
  }],
  "quarters": [{
    "quarter":"2026-Q1",
    "statements":[{"stream":"A","gross":1300,"units":10,
                   "deductions":{"returns":100},"reported":130}]
  }]
}
```

净额 1200，应计 100 + 30 = 130，冲抵 20 和 10，无需补足，预扣 10，实付 90.00，无预警。

## JSON 输入

仅 tolerance_pct 和 deductions 内各键可省略。拒绝重复键、额外字段、布尔数值、负数及非有限数。键名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后同样拒绝。
数值可用普通十进制数或数字字符串，两者均拒绝科学计数法。整数部分 1 至 15 位，小数最多 6 位。除计件单价外，金额最多 2 位小数。件数须为整数，百分数 0 至 100（5 表示 5%）。非百分数最大 999999999999999.99。负零按零处理。
标识 id、pool、stream、territory、channel 均为区分大小写的脱敏代码，首位英文字母，后续仅英文字母、数字、下划线或短横线，总长 1 至 32。除 allowed 外每个数组 1 至 1000 项。

|层级|字段及约束|
|---|---|
|根|pools、streams、quarters 数组，withholding_pct 预扣百分数，tolerance_pct 少报容差百分数（默认 5，拟议 / PENDING_POLICY_PARAM）|
|pools[]|id 池内码全局唯一，advance、mg 为首季期初未冲预付与保底金额，quarterly_mg 为每季固定保底额。池须被引用|
|streams[]|id 流代码全局唯一，pool 引用池，territory 区域、channel 渠道。每项独立指定 basis、tiers、cap_pct 合计扣限百分数、allowed 许可扣项数组|
|allowed|从 returns 退货、vat 增值税、distributor_fees 分销费中选取，不重复，可空|
|tiers[]|up_to 严格递增正上限，末档且仅末档为 null。basis 为 revenue 时上限为净额、rate 为百分数，units 时上限为件数、rate 为计件单价（最多 6 位小数，可小于一分）|
|quarters[]|quarter 为 YYYY-Q1 至 YYYY-Q4（年份 1000 至 9999），连续递增，statements 数组逐季覆盖每流恰好一次，无业务也须报零|
|statements[]|stream 引用流，gross 毛额，units 净计费件数（计件时正毛额须有件数），reported 为冲抵前申报版税金额，deductions 为扣项金额对象，可空|
|deductions|可含 returns、vat、distributor_fees、other（其他禁扣），缺项视作零|

## 计算与边界

单币种。各流按季度重置阶梯，按输入流匹配区域和渠道，调用方负责归集及防止同一销售重复入账。
Decimal 按 ROUND_HALF_UP 舍入至分。扣限按毛额乘扣限比例取分。禁扣单列，许可合计与扣限取小，超额剔除。即使申扣超过毛额也照常审计。
净额为毛额减认可额。各档仅计超过前档上限且不超过本档上限的部分，乘对应比例或件价，合计后每流取分。
对账按每季每流计算差额为应计减申报，少报率以应计为分母，显示取两位，判断用未舍入比例。

|判断|结果|
|---|---|
|禁扣金额 > 0|CRITICAL DISALLOWED_DEDUCTION|
|许可合计 ≤ 扣限 / > 扣限|正常 / CRITICAL CAP_EXCEEDED|
|差额 < 0 / = 0|WARNING OVER / 无差异预警|
|差额 > 0 且少报率 ≤ 容差|WARNING UNDER|
|少报率 > 容差|CRITICAL AUDIT_COST_REVIEW，复核被许可方承担审计费条件（拟议 / PENDING_POLICY_PARAM）|

同池共享冲抵，独立池互不冲抵。每季池应计合计先冲期初预付再冲期初保底，余款为 residual。
补足 top_up = max(季保底 − 本季应计, 0)，按应计考核，冲抵不改变考核基数。
补足计入下季可冲保底。税前应付 = 余款 + 补足，池季预扣税取分后扣除。假定按期支付，预警不改变重算。
不处理年累计阶梯、跨币种、负数追溯、期中新预付或实付凭证核验。

## JSON 输出

数值均为不带指数的十进制字符串。除计件单价 `bands[].rate` 和未舍入的 `bands[].exact_fee` 外，金额固定两位小数。件数以整数输出。百分数中，非空的 `gap_pct` 固定两位小数，其余百分数去掉小数末尾的零。Markdown 展示核心对账表和风险。

- 根含 title、policy、disclaimer、tolerance_pct、withholding_pct、total_payable（各池各季实付合计）、quarters 数组。
- quarters[] 含 quarter、statements、pools、alerts 三个明细数组及季度标识。
- statements[] 含 stream、pool、territory、channel、basis、units、gross、deductions、cap_pct、cap 扣限、accepted 认可、disallowed 禁扣、excess 超限、net 净额、bands 数组、earned 应计、reported、gap 差额、gap_pct 差额百分数（应计为零时 null）。
- bands[] 仅列实际使用档。revenue 的 base 为分段净额，rate 为百分数。units 的 base 为分段件数，rate 为计件单价。两种 rate 均保留有效精度，去掉小数末尾的零，输出 0 至 6 位小数。exact_fee 为该档未舍入的版税，位数可变。各档合计后才将 earned 舍入至分。
- pools[] 含 pool、earned、cumulative 自首季累计应计、quarterly_mg、opening_advance、opening_mg、used_advance、used_mg、closing_advance、closing_mg（分别为期初、冲抵、期末）、residual、top_up、due 税前应付、withholding 预扣、payable 实付。
- alerts[] 含 stream、level、code，见边界表。无预警为空数组。

例如将上例改为 `basis="units"`，仅设一档 `up_to=null`，按 10 件计费。读取单价时应保留全部小数位，提前取分会改变应计金额。

|输入 rate|输入 reported|输出 bands[0].rate|输出 bands[0].exact_fee|输出 earned|
|---|---|---|---|---|
|`"2.00"`|20|`"2"`|`"20"`|`"20.00"`|
|`"0.005000"`|`"0.05"`|`"0.005"`|`"0.050"`|`"0.05"`|

## 资源索引

- `engine.py` 计算与命令行入口
- `test_engine.py` 标准库回归测试
- `SKILL.md` 参数、规则及示例
