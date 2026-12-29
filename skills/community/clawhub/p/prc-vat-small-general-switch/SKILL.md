---
name: prc-vat-small-general-switch
display_name: "中国企业增值税小规模纳税人 vs 一般纳税人（500 万红线）税负临界点与进项抵扣比选器"
version: "1.0.0"
description: "Compare six VAT scenarios, rolling sales exposure and B2B cash profit."
description_zh: "以连续月份销售额监测登记风险，比较专票报价、增值税及附加和现金利润。"
---
# 使用示例

适用于登记前预算、采购抵扣规划和专票议价。全部税率、减免及门槛均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不用于正式纳税申报或最终审计。登记条件、优惠和抵扣资格须另行核实。

在技能目录中执行，Python 3.10+，仅用标准库。必选且互斥的来源为 `--demo` 或 `--input PATH`。
可选 `--format json|md`（默认 json）、`--strict-exit`，帮助 `-h` 或 `--help`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

将以下完整示例保存为 UTF-8 的 case.json。累计 5000000.00 元，预期 WARN、退出 0。
13% 对 1% 时，小规模含税报价降低 12000.00 元，一般应缴增值税 2600.00 元。

```json
{
  "sales": 100000, "purchases": 80000, "other_cost": 5000,
  "input_rate_pct": 13, "deductible_pct": 100,
  "months": [
    {"month":"2025-01","taxable_sales":400000},
    {"month":"2025-02","taxable_sales":400000},
    {"month":"2025-03","taxable_sales":400000},
    {"month":"2025-04","taxable_sales":400000},
    {"month":"2025-05","taxable_sales":400000},
    {"month":"2025-06","taxable_sales":400000},
    {"month":"2025-07","taxable_sales":400000},
    {"month":"2025-08","taxable_sales":400000},
    {"month":"2025-09","taxable_sales":400000},
    {"month":"2025-10","taxable_sales":400000},
    {"month":"2025-11","taxable_sales":400000},
    {"month":"2025-12","taxable_sales":600000}
  ]
}
```

## 输入约定

所有字段必填，不接受重复或额外字段。数值可用 JSON 数或十进制字符串，非负，整数部分最多 15 位，
JSON 数和数值字符串均拒绝指数记法。拒绝多余前导零、布尔、数值字符串中的空白及非有限值。
月份标识和数值字符串均拒绝 C0、DEL 和 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义后的字符。
负零归零。金额单位元，最多两位小数，百分数最多六位，13 表示 13%。

|字段|业务含义|
|---|---|
|sales|本次模拟不含税销售额 S，须大于零，独立于历史，不自动计入雷达|
|purchases|不含税采购总额 P，两身份承担相同含税采购成本|
|other_cost|其他现金支出 C，不含上述采购，无抵扣|
|input_rate_pct|统一采购税率 i，限 13、9、6|
|deductible_pct|一般身份可抵扣发票覆盖的不含税采购额占 P 比例 r，0 至 100，P 为零时须填零，范围内的正值构成数值冲突|
|months|至少 12 个对象，month 为唯一月份标识 YYYY-MM（0001 至 9999 年），须逐月连续升序，taxable_sales 为当月不含税应税销售额|

## 模型与边界

仅取末尾 12 个月，较早月份仍校验。生成报告时默认退出 0，使用 `--strict-exit` 时按下表退出。
演示累计 5040000.00 元。历史超限不能凭本次窗口下降推断登记义务消失。

|窗口累计额 T（元）|level|严格退出|
|---|---|---|
|T < 4500000|OK|0|
|4500000 ≤ T ≤ 5000000|WARN|0|
|T > 5000000|CRITICAL，模型触发强制转登记复核|2|

参数错误、JSON 解析错误、字段格式或范围错误在两种模式下均退出 1。
各字段校验通过后，若 `purchases=0` 且 `0 < deductible_pct ≤ 100`，则发生数值冲突，默认退出 1，使用 `--strict-exit` 时退出 2。
错误和冲突均只向 stderr 写入提示，stdout 为空。上述示例仅将采购改为 0 即触发冲突，同时将抵扣比例改为 0 则仍为 WARN、退出 0。

- 公式中百分数先除以 100。一般税率 g 依次取 13%、9%、6%，各配小规模征收率 s 为 1%、3%。
- 城建 7%、教育 3%、地方教育 2%，合计 a=12%。小规模按六税两费减半假设，仅对上述附加乘 50%。
- 一般增值税 V=max(0,Sg−Pir)，税费 G=V(1+a)。小规模增值税 Ss，税费 B=Ss(1+a/2)。
- G=B 的精确占比为 [Sg(1+a)−B]/[Pi(1+a)]。分母为零无解，超过 100% 不可达；等于 100% 可达。高于临界点时一般税费更低。
- 假设客户对两种专票均全额抵扣，客户净成本同为 S。小规模从一般含税报价下调 S(g−s)。现金利润为含税报价减 P(1+i)+C 再减本身份税费。税负相等时现金利润仍可能不同。
- Decimal 以未舍入值计算差额和排名，展示按 ROUND_HALF_UP 独立舍入，明细相加可能有分差。未用进项不计现金退税。
- 不含所得税、免税起征、跨期留抵抵减、差额计税、特殊登记例外及一般身份可能享受的优惠。税率按业务核实，利润排名不决定适用身份。超限时小规模仅作假设对照。

## JSON 输出

根对象含 title、policy、disclaimer（字符串）和下列三个字段。数值均为定点字符串，金额两位，税率及减免百分数两位，占比百分数六位，精确分式保留原精度。

- radar 对象含 start、end（首末月），sales（累计）、warn_at（预警线）、cap（上限）、headroom（上限减累计）、level、message（提示）。
- assumptions 对象含 sales、purchases、other_cost、input_rate_pct、deductible_pct（同输入），cash_cost（含税总现金成本）、urban_pct、education_pct、local_education_pct、small_relief_pct（三项附加率和小规模减免率）。
- comparisons 为六项数组，每项含下表字段。

|字段|说明|
|---|---|
|general、small|一般与小规模明细对象，结构见下|
|break_even|对象含 numerator、denominator（占比分子和分母），ratio_pct（临界百分数，分母零时为 null），reachable（布尔，精确值在 0 至 1 内且分母正）|
|small_discount|小规模含税降价额|
|general_minus_small_tax、general_minus_small_profit|一般减小规模的税费差、现金利润差|
|profit_leader|现金利润较高方 general 或 small，相同为 tie|

明细对象含 rate_pct（税率）、gross_quote（含税报价）、output_vat（销项或征收额）、input_credit（具备抵扣条件的进项，小规模为零）、
unused_credit（超过销项部分）、vat（应缴）、urban、education、local_education（三项附加）、surtax（附加合计）、tax_total（税费总额）、cash_profit（现金利润）。

## 资源索引

- `engine.py` 提供离线 CLI 及演示。
- `test_engine.py` 包含边界、命令行和本文示例回归测试。
