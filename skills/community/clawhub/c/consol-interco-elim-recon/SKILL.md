---
name: consol-interco-elim-recon
display_name: "集团合并报表关联交易抵销（IC 核对）、未实现内部损益与外币折算差额（CTA）审计器"
version: "1.0.0"
description: "Reconcile reciprocal entries, allocate deferred profit and check translated group balances."
description_zh: "单期关账时按统一汇率核对内部往来、存货及固定资产收益、递延税和报送 CTA。"
---
# 集团合并辅助核对

仅作辅助会计核对，不构成注册会计师审计意见或最终审计结论。所有容差和演示参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

从仓库根目录运行。将下方脱敏 JSON 保存为 input.json。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md` 默认 md。正常返回 0，输入或参数错误返回 1，指定 `--strict-exit` 且有 CRITICAL 返回 2，只有 WARNING 仍为 0。演示含两种预警。

```json
{
  "currency":"CNY","parent":"P","tolerance":"1.00",
  "rates":[
    {"id":"CNY","closing":1,"average":1},
    {"id":"USD","closing":7,"average":6.8}
  ],
  "entities":[
    {"id":"P","currency":"CNY","historical":1,"nci_pct":0,"assets":5000,"liabilities":2000,"equity_base":2700,"profit":300,"reported_cta":0},
    {"id":"S","currency":"USD","historical":6,"nci_pct":20,"assets":500,"liabilities":200,"equity_base":250,"profit":50,"reported_cta":260}
  ],
  "ic":[
    {"id":"A","entity":"P","counterparty":"S","account":"AR","currency":"CNY","amount":700},
    {"id":"B","entity":"S","counterparty":"P","account":"AP","currency":"USD","amount":100}
  ],
  "transfers":[
    {"id":"I","seller":"S","buyer":"P","kind":"inventory","ending_ic_inventory":100,"seller_gross_margin_pct":30,"tax_pct":25},
    {"id":"F","seller":"P","buyer":"S","kind":"fixed_asset","price":300,"carrying_value":200,"excess_depreciation":10,"tax_pct":25}
  ]
}
```

此例无预警，理论 CTA 为 260.00，合并资产 7710.00，负债 2700.00，权益 5010.00，利润 550.00，少数股东减少 4.50。

## 输入契约

UTF-8 单一 JSON 对象，字段如上，全部必填，禁止额外字段及重复键。各数组最多 10000 行，id 在各自数组内唯一。标识为大写英文字母开头的 1 至 32 位大写字母、数字或下划线，币种为三位大写字母。
数值用普通十进制数或其字符串，整数最多 16 位，金额最多 2 位小数，汇率和百分数最多 8 位小数。禁止指数、非有限值及布尔值。除明确有符号项外均非负。百分数按 0 至 100 输入。

- currency 为列报币，parent 为母公司 id，tolerance 为列报币 IC 容差（拟议 / PENDING_POLICY_PARAM），无默认值。
- rates 至少一行，id 为币种，closing 期末、average 平均均为每单位原币对应的正列报币金额。须覆盖所有币种，列报币各汇率含历史汇率均为 1。
- entities 至少两行。id 为主体，currency 为本位币，historical 为正历史汇率，nci_pct 为少数股权比例且小于 100。母公司用列报币且比例为零。assets、liabilities、equity_base、profit 为原币资产、负债、不含本期利润的基础权益、本期净利润。后两项及列报币 reported_cta（报送累计折算差额）允许负数。
- ic 可空。id 为分录标识，entity 与 counterparty 为不同已登记主体，currency 为交易币，amount 为正数。account 按下表匹配。
- transfers 可空。id 为转让标识，seller、buyer 为不同已登记主体，tax_pct 为适用税率。金额均为列报币。kind 为 inventory 时只另填 ending_ic_inventory（期末内部存货）与 seller_gross_margin_pct（卖方毛利率）。fixed_asset 时只另填 price（正售价）、carrying_value（转让时账面价值）、excess_depreciation（本期多提折旧），售价减账面价值须覆盖多提折旧。

## 规则与边界

金额逐笔按 Decimal ROUND_HALF_UP 舍入到分。按左方主体、右方主体和左科目汇总，右科目交换主体后归组，缺边按零。仅抵销两侧较小额，差额留待核对。

|左科目 / 右科目|汇率|合并影响|
|---|---|---|
|AR / AP、LOAN / BORROWING|期末|资产负债同减|
|REVENUE / COGS|平均|收入成本同减，净利润不变|
|DIVIDEND_INCOME / DIVIDEND_PAID|平均|假设同期间确认，冲减股利收益并转回等额分配，权益净额不变|

基础权益按历史、本期利润按平均、资产负债按期末分别折算。理论 CTA = 原币（基础权益 + 利润）按期末折算额 − 折算基础权益 − 折算利润。合并权益包含报送 CTA。独立核对原币及折算后平衡，保留分位舍入差异。

存货收益 = 期末内部存货 × 毛利率。固定资产收益 = 售价 − 账面价值 − 多提折旧。逐笔以舍入收益乘税率确认递延所得税资产，税后差额等额减少资产、利润及权益。按卖方少数股权比例分摊税后减少额，归母取余数。

|检查|结果|
|---|---|
|IC 左减右绝对值为零、正且小于容差、正且等于容差、大于容差|依次无提示、WARNING、WARNING、CRITICAL（IC_DIFFERENCE）|
|原币、折算后、合并资产减负债减权益非零|CRITICAL（LOCAL_IMBALANCE、TRANSLATED_IMBALANCE、GROUP_IMBALANCE）|
|报送减理论 CTA 非零|CRITICAL（CTA_MISMATCH）|
|往来抵销后资产或负债为负、扣除未实现收益后税前资产为负|CRITICAL（IC_EXCEEDS_BALANCE 取较小余额、NEGATIVE_ASSETS_BEFORE_DTA 取税前资产）|

## JSON 输出

根对象含 policy、disclaimer、currency、tolerance 及下表各项。金额均为两位小数字符串，除 local_variance 和对应原币预警外均为列报币。

|字段|内容|
|---|---|
|translations[]|id, currency, assets, liabilities, equity_base, profit, expected_cta, reported_cta, local_variance, variance（折算后差额）|
|pairs[]|entity, counterparty, account, reciprocal, left, right, eliminated, variance（左减右）|
|adjustments[]|id, seller, buyer, kind, unrealized, dta, net, parent, nci（收益、递延税资产增加、税后减少、归母及少数股东减少）|
|consolidated|assets, liabilities, equity, profit, cta（报送合计）, unrealized, dta, parent_reduction, nci_reduction, variance（合并差额）|
|alerts[]|level, code, ref（主体、双方/科目或 GROUP）, variance|

## 局限

输入为同一期且已完成投资与权益等其他抵销的汇总底稿。仅模拟本期正收益、递延税资产全额可确认、单一历史汇率及直接持股。转让明细独立提供，不从往来推断。未覆盖跨期转回、亏损转让、减值、商誉、完整少数股东权益余额或凭证真实性核验。预警时汇总仅供排查。

## 资源索引

- `engine.py` 提供 CLI 与脱敏演示。
- `test_engine.py` 提供边界、输入、文档示例及 CLI 回归测试。
