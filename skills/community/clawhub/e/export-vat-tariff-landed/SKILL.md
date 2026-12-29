---
name: export-vat-tariff-landed
display_name: "跨境外贸出口退税（免抵退）、海关关税完税价与 Incoterms 贸易落地成本核算器"
version: "1.0.0"
description: "Compare five trade quotes, import taxes, export VAT relief and spot versus forward margins offline."
description_zh: "按独立报价测算跨境落地成本、免抵退或免退金额，识别缺项与汇率亏损。"
---
# 跨境贸易报价与退税测算

用于询报价复核、运保费拆分、退税资金安排及远期锁汇比较。仅供贸易财务辅助测算，不作为正式报关、退税申报或最终审计依据。
所有税率、从量税单价与预警阈值均为拟议 / PENDING_POLICY_PARAM。示例中的 HS 是占位编码。

## 使用示例

在技能目录执行，Python 3.10+，仅用标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
成功返回 0，启用 `--strict-exit` 时有 CRITICAL 返回 2（演示含缺码和远期亏损）。输入或参数错误返回 1，错误写入 stderr。

```json
{
  "quotes": [
    {
      "id": "A", "term": "FOB", "mode": "免抵退", "hs": "000000",
      "quote": 10000, "quantity": 100, "inland": 200, "port": 100,
      "freight": 500, "insurance": 50, "delivery": 80,
      "specific": 2, "tariff_rate": "0.05", "import_vat_rate": "0.1",
      "excise_rate": "0.05", "vat_rate": "0.13", "refund_rate": "0.09",
      "credit_cny": 3000, "cost_cny": 54000, "spot": "7.2", "forward": "7.0"
    }
  ]
}
```

示例 DDP 为 13138.16，即期现金退税 3000.00 元，免抵 3480.00 元，净利率 18.000000%。

## 输入约定

UTF-8 JSON（可带 BOM）顶层仅有 quotes 数组，1 至 1000 个独立方案，无跨方案留抵共用或汇总。拒绝重复键和多余字段。
字符串不得包含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后解码出的控制字符也拒绝。此检查优先于缺报判定。
数值接受普通十进制 JSON 数字或十进制字符串，非负且不超过 10^12，拒绝布尔值与非有限数。字符串使用 ASCII 数字，不允许空白或加号。
两种形式均禁止指数记法。例如 `"quote": 10000` 和 `"quote": "10000"` 均可用，`"quote": 1e4` 和 `"quote": "1e4"` 均为输入错误（退出 1）。
金额最多两位小数，数量、单价 specific、汇率和比例最多八位。除标明例外均必填。

|字段|含义与边界|
|---|---|
|id|唯一且区分大小写，英文字母开头，限英文字母、数字、下划线、短横线，共 1 至 40 位|
|term / quote|EXW、FOB、CFR、CIF、DDP 之一及正的整单报价|
|mode|免抵退 或 免退|
|hs|6、8 或 10 位 ASCII 数字字符串，可缺报|
|quantity / specific|正计税数量及每单位从量税，单位须匹配|
|inland / port / freight / insurance / delivery|起运内陆费、港杂费、国际运输费、保险费、目的地配送费，均为整单金额|
|tariff_rate / import_vat_rate / excise_rate|进口从价关税率、增值税率、消费税率|
|vat_rate / refund_rate|出口侧征税率、退税率，后者可缺报。全部比例以 1 表示 100%，范围 [0,1]，消费税率须小于 1|
|cost_cny|人民币不含税货物及其他成本合计，含采购成本，不含上述物流、进口税与征退差|
|credit_cny|分配给本方案的期末留抵人民币额，已考虑不得抵扣转出，免退模式填 0 或其他非负金额均不参与计算|
|purchase_cny|仅免退模式必填，其他模式禁止，正的不含税可退税采购额（人民币），不得超过同方案 cost_cny|
|spot / forward|即期、远期汇率，均为每单位报价币对应的正人民币金额|

## 计算规则与边界

所有非人民币金额使用同一报价币。按下列等式从任意一档正推或倒推，EXW ≤ 0 判输入无效。

- FOB = EXW + inland + port，CFR = FOB + freight，CIF = CFR + insurance。
- 模拟完税价为 CIF。关税 = CIF × tariff_rate + quantity × specific。仅使用一种关税时另一项填零。
- 组成计税价 = (CIF + 关税) / (1 − excise_rate)。分别乘 excise_rate、import_vat_rate 得消费税和进口增值税。
- DDP = 组成计税价 × (1 + import_vat_rate) + delivery。假设进口税费和配送全部转嫁，按含进口增值税的落地总支出列示。
- 即期、远期分别折算。免抵退基数为 FOB × 汇率，免退基数为 purchase_cny。不得免征和抵扣成本 = 基数 × (vat_rate − refund_rate)，理论退税 = 基数 × refund_rate。
- 免抵退按下表拆分。免退假设全部符合退税条件，现金等于理论额，免抵为零。
- 净利润 = EXW × 汇率 − cost_cny − 不得免征和抵扣成本。净利率 = 净利润 / 人民币 FOB × 100%。以 FOB 为统一收入基准，退税不重复计入收益。
- Decimal 精度 160，ROUND_HALF_UP。理论退税先舍入到分再拆分，其他金额仅输出时舍入到分，百分数保留六位。各项独立舍入可能有尾差。

|条件|结果|
|---|---|
|留抵 <、=、> 理论退税|现金依次为留抵、理论额、理论额，免抵为理论额减现金|
|hs 或 refund_rate 缺键、null、空白字符串|MISSING_HS 或 MISSING_REFUND_RATE，缺码仍按所填税率试算|
|退税率 <、=、> 征税率|正征退差、零征退差、RATE_CONFLICT|
|免退 purchase_cny <、=、> cost_cny|小于或等于时成本一致，大于时每方案报一次 PURCHASE_COST_CONFLICT，提示超出金额，严格模式退出 2|
|按填报金额计算的未舍入利润 <、=、> 0|亏损报 NEGATIVE_MARGIN，保本或盈利不报该项。成本冲突时仍检查亏损。退税率缺报或冲突时，仅在未扣征退差已亏损时提示亏损|

以上例改为免退并填 `purchase_cny=80000`，若保留 `cost_cny=54000`，采购额超出总成本 26000.00 元，两种汇率的净利润和净利率均待核。若总成本改为 80000 元，则即期、远期净利润分别为 -13360.00、-15300.00 元，分别提示亏损。

## JSON 输出

- 顶层 title、policy、disclaimer 为标题、参数标记与免责声明字符串。alerts 为数组，每项含 id、level（CRITICAL）、code（见表）、message。无警返回空数组。
- quotes 按原顺序返回 id、term、mode、costs、spot、forward。所有数值输出为定点字符串。
- costs 含 EXW、FOB、CFR、CIF、DDP、ad_valorem（从价）、specific_duty（从量）、tariff（合计关税）、excise（消费税）、import_vat（进口增值税）。
- spot 和 forward 均含 fx（汇率）、fob_cny（人民币 FOB）、tax_base_cny（退税基数）、non_refundable_cny（征退差成本）、theoretical_cny（理论退税）、cash_cny（现金）、offset_cny（免抵）、profit_cny（净利润）、margin_pct（净利率百分数）。退税率缺报或冲突时仅前两项有值，其余为 null。
- 发生 PURCHASE_COST_CONFLICT 时，不自动改写成本或采购额。退税率有效时仍按填报采购额试算退税与征退差。两种情景的 profit_cny、margin_pct 均为 null，Markdown 用“—”表示待核。

不核实 HS 归类、税率有效期、贸易术语适用运输方式、风险转移、海关估价调整或退税资格。不含免税料件抵减、其他税费和企业所得税。实际申报须按业务凭证及适用政策复核。

## 资源索引

- `engine.py` 提供离线计算、内置演示和报告。
- `test_engine.py` 覆盖边界、异常输入与 CLI，执行 `python -X utf8 -m unittest discover -s . -p "test_*.py" -v`。
