---
name: renewable-ppa-lcoe-curtail
display_name: "风电/光伏 PPA 购电协议弃风弃光率（Curtailment）、容量因子与平准化度电成本（LCOE）核算器"
version: "1.0.0"
description: "Audit wind and solar PPA invoices, discounted LCOE, tariff margins and debt coverage."
description_zh: "复核集中式风电或光伏月度电量结算，测算折现度电成本与偿债压力。"
---
# 风光 PPA 结算与项目经济性复核

适用于单个集中式风电或光伏项目的月度对账、融资压力测算和购电价复核。
本工具仅辅助核算，不构成最终审计结论或授信意见。项目参数和阈值均为**拟议 / PENDING_POLICY_PARAM**，须对照合同确认。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input example.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。路径不得含控制字符。可选 `--format json|md`，默认 md。
可选 `--strict-exit` 使 CRITICAL 返回 2，正常或仅 WARNING 返回 0。未开启时有效输入返回 0。
输入或参数错误返回 1，错误写入标准错误。演示第二月偏差为 1 MWh，以上命令依次返回 2、0、0。
第三条命令使用以下脱敏 example.json，预期无告警。

```json
{
  "nameplate_mw": 100, "year1_potential_mwh": 240000,
  "life_years": 25, "capex": 400000000, "annual_opex": 9000000,
  "wacc": 0.06, "degradation": 0.005, "tariff": 260, "cpi": 0.02,
  "annual_debt_service": 35000000, "min_dscr": 1.2, "curtailment_cap": 0.08,
  "months": [
    {"month": "2024-01", "actual_mwh": 19500, "curtailed_mwh": 500,
     "potential_mwh": 20000, "deemed_cap_mwh": 600, "invoice_mwh": 20000}
  ]
}
```

## JSON 输入

UTF-8 对象，允许 BOM。示例中所有键均必填，拒绝未知键和重复键。
路径、JSON 键和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义解码后的字符。
除年月、寿命和数组外，使用非负普通十进制数或数字字符串，整数部分最多 16 位，小数最多 8 位。
数字和数字字符串均拒绝科学计数法。拒绝布尔值和非有限数。负零归零。金额按元，单价按元/MWh，比率为小数。

|根字段|口径|
|---|---|
|nameplate_mw, year1_potential_mwh|正装机 MW，正首年潜在电量，后者不超过装机乘 8760 小时|
|life_years|JSON 整数 20 至 25，含两端|
|capex, annual_opex|期初投资、每年末固定运营成本|
|wacc, degradation|年度折现率 [0,1]、年度发电衰减率 [0,1)|
|tariff, cpi|首年合同电价、每年复合上调率 [0,1]|
|annual_debt_service, min_dscr|每年固定还本付息额、偿债覆盖倍数下限，均须为正|
|curtailment_cap|月度融资弃电率上限 [0,1]|
|months|1 至 300 个完整结算月对象，可跳月，总实发须为正|

|月字段|口径|
|---|---|
|month|唯一月标识 YYYY-MM，公历 0001 至 9999 年，严格递增|
|actual_mwh, curtailed_mwh|实发和电网限发电量|
|potential_mwh|须等于实发加限发，大于零且不超过装机乘当月小时数|
|deemed_cap_mwh|当月可补偿弃电量上限，不跨月结转|
|invoice_mwh|发票申报电量，用于对账，允许超报|

## 规则与边界

月小时数为公历天数乘 24。净容量因子为实发除以装机与小时数之积，弃电率为限发除以潜在。
视同发电取限发和当月补偿上限的较小值，余量无补偿。应结为实发加视同发电，偏差为发票减应结。

设样本合计实发、视同发电、潜在电量分别为 A、D、G。第 t 年从 1 起算。
年度潜在量为首年潜在量乘 (1−degradation)^(t−1)，分别乘 A/G 和 (A+D)/G 得实发和应结。
LCOE = [capex + Σ annual_opex/(1+wacc)^t] / [Σ 实发量_t/(1+wacc)^t]。
年电价为 tariff × (1+cpi)^(t−1)，价差为年电价减 LCOE。
收入为年电价乘应结量，DSCR 为收入减运营成本后除以年还本付息额。

|告警码|触发条件|等级|
|---|---|---|
|INVOICE_VARIANCE|月偏差绝对值 > 0.01 MWh|CRITICAL|
|CURTAILMENT_CAP|月弃电率 > curtailment_cap|CRITICAL|
|UNCOMPENSATED|月无补偿电量 > 0|WARNING|
|NEGATIVE_MARGIN|年电价 < LCOE|CRITICAL|
|LOW_DSCR|年度 DSCR < min_dscr|CRITICAL|

等于阈值均不触发对应告警。Decimal 精度 800，阈值按未舍入量交叉相乘判断。
JSON 和 Markdown 通常按 ROUND_HALF_UP 保留最多 8 位小数，去尾零。临界差异可能小于显示精度。
若正电量（字段名以 `_mwh` 结尾）小于 0.000000005 MWh，改按 ROUND_HALF_UP 保留 8 位有效数字，
仍用定点格式并去尾零。恰好 0.000000005 MWh 显示为 0.00000001，零显示为 0。
LCOE 使用未按显示精度舍入的折现实发电量。

## JSON 输出

根对象如下。除寿命和年序为整数外，数值均为定点十进制字符串。

- `policy` 为拟议参数标记，`disclaimer` 为辅助工具声明。
- `parameters` 含除 months 外全部根输入字段，另含对账容差 tolerance_mwh。
- `months[]` 含全部月输入字段及 hours、net_capacity_factor、curtailment_rate、deemed_mwh、uncompensated_mwh、payable_mwh、variance_mwh，依次为小时、净容量因子、弃电率、视同、无补偿、应结及有符号偏差。
- `summary` 含 actual_mwh、potential_mwh、deemed_mwh 合计，以及按合计电量和样本总小时计算的 net_capacity_factor、curtailment_rate。
- `economics` 含成本现值 pv_cost、折现实发 pv_generation_mwh、单位成本 lcoe。
- `years[]` 含 year、generation_mwh、payable_mwh、tariff、margin、revenue、dscr，依次为年序、实发、应结、电价、价差、收入、偿债覆盖倍数。
- `alerts[]` 含 level、code、period、message，分别为等级、告警码、月份或年序字符串、中文提示。无告警时为空数组。

样本比例固定外推，不预测未来调度或逐月重算上限。模型不含税费、残值、储能套利和分期债务结构。
月度仅核对电量，年度价差为单年电价对全寿命单位成本的压力比较。

## 资源索引

- `engine.py` 提供 CLI、内置演示与中文报告。
- `test_engine.py` 提供边界、异常、示例和进程内 CLI 回归测试，不启动子进程。
