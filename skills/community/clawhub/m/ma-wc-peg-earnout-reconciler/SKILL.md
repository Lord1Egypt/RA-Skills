---
name: ma-wc-peg-earnout-reconciler
display_name: "并购交易（M&A）营运资金基准（WC Peg）、净债务调整与对赌（Earn-Out）里程碑结算核验器"
version: "1.0.0"
description: "Reconcile closing prices, working capital collars and annual earn-outs with cumulative catch-up and indemnity offsets."
description_zh: "核验并购交割价、营运资金调整、净债务和跨年对赌追补与赔偿抵扣。"
---
# 并购交割与对赌核验

适用于交割报表对账、营运资金条款试算及年度对赌复核。
仅供并购财务辅助核验，不构成法律意见、会计签认或最终审计结论。
全部阈值、曲线、容差及抵扣规则均为拟议 / PENDING_POLICY_PARAM。演示为虚构数据。

## 使用示例

在技能目录运行 Python 3.10+，仅需标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 和 `--input` 必选其一。路径为 `-` 时读取标准输入。输入为 UTF-8 JSON，可带 BOM。
`--format` 取 json 或 md，默认 md。帮助用 `-h` 或 `--help`。
正常输出返回 0，指定 `--strict-exit` 且有 CRITICAL 时返回 2，参数或输入错误返回 1。
演示严格模式返回 2。以下 case.json 返回 0，核算价 940.00，第二年追补 20.00，累计净付 95.00。

```json
{
  "closing": {
    "ev": 1000, "cash": 50, "debt": 80, "unfunded_pension": 10,
    "deferred_revenue_haircut": 5, "unpaid_taxes": 5, "seller_expenses": 20,
    "closing_wc": 120, "peg": 100, "wc_mode": "deadband", "band": 10,
    "buyer_price": 940, "seller_price": 941, "tolerance": 1
  },
  "plan": {
    "kind": "linear", "catch_up": true, "threshold": 80, "target": 100,
    "max": 120, "target_payout": 50, "max_payout": 80
  },
  "years": [
    {"id": "A", "year": 1, "actual": 70, "holdback": 5},
    {"id": "B", "year": 2, "actual": 130, "holdback": 0}
  ]
}
```

## JSON 输入

根对象仅含 closing、plan、years。所列字段均必填，按曲线区分字段。拒绝重复键和额外字段。
数值为普通十进制 JSON 数或字符串，可带负号，整数部分 1 至 18 位，小数最多 2 位。
数值和数值字符串均拒绝指数记法。拒绝布尔数值、非有限数及数值字符串中的空白。负零归零。除特别说明外数值非负。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。
金额统一币种和单位，业绩指标各期同口径，按 Decimal ROUND_HALF_UP 舍入至两位。

- closing.ev 为企业价值，cash 为交割现金，debt 为基础债务。
  unfunded_pension 为养老金缺口，deferred_revenue_haircut 为已算好的递延收入折减金额，
  unpaid_taxes 为未缴税。三项均不应计入基础债务或重复计入营运资金。
- seller_expenses 为卖方交易费用。closing_wc、peg 为交割净营运资金及基准，均可负。
  wc_mode 和 band 见下表。buyer_price、seller_price 为双方交割报价，可负。tolerance 为绝对金额容差。
- plan.kind 为 cliff 或 linear。两者均需 catch_up（JSON 布尔）、threshold、max_payout（正数）。
  仅 linear 还需 target、max、target_payout，满足 threshold < target < max 和 0 < target_payout ≤ max_payout。
- years 为 1 至 100 条年度记录。id 为唯一字符串，1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、点、下划线或连字符。
  year 为 1 至 9999 的整数，逐年连续递增。actual 为当年业绩，可负。holdback 为当年新增托管赔偿待抵扣金额。

## 规则与边界

设 d 为 closing_wc 减 peg，b 为 band。

|规则|边界内或低于门槛|超出边界或达到门槛|
|---|---|---|
|dollar_for_dollar|只允许 b = 0|始终调整 d|
|deadband|绝对偏差 ≤ b 时为零|仅调超出部分，保留方向|
|tipping|绝对偏差 ≤ b 时为零|全额调整 d|
|三项绝对价差|≤ tolerance 无提示|> tolerance 各自触发 CRITICAL|
|cliff|低于 threshold 为零|达到即付 max_payout|
|linear|不高于 threshold 为零|分两段直线插值，目标点付 target_payout，达到 max 后封顶|
|待抵余额|期末为零无提示|期末正数触发 WARNING|

净债务为基础债务加三项类债务再减现金。交割价为企业价值减净债务、减卖方费用、加营运资金调整。

累计参考将同一年度曲线的全部业绩节点和支付节点乘已过期数，代入累计业绩。
年度奖励与累计参考各自舍入到分。开启追补时，当年毛额取年度奖励与“累计参考减往年累计毛额”中较大者。
关闭时仅付年度奖励。追补可使当年毛额超过单年上限，不追回历史奖励。
先算毛额，再以毛额为限抵扣往年余额和本年新增扣留，余款结转。抵扣不恢复奖励额度。
不处理年度曲线变更、托管释放、利息、折现或税务认定。输入分类和依据须另行核实。

## 报告输出

Markdown 年度表用行内代码显示编号，保留 `A` 和 `__A__` 等编号的字面区别。JSON 原样保留编号。

### JSON 输出

所有金额及业绩值为两位小数字符串，year 为整数，catch_up 在 plan 中为布尔值。

- policy、disclaimer 为拟议标记及辅助核验声明。
- closing 回显全部交割字段，另含 wc_gap（d）、wc_adjustment（调整）、indebtedness（含类债务总额）、
  net_debt、closing_price，以及 statement_variance（双方）、buyer_variance、seller_variance（各方对核算价）三项绝对差。
- plan 回显适用曲线字段。years 各行回显输入，另含 actual_total（累计业绩）、annual（年度奖励）、
  cumulative（累计参考，即使关闭追补也展示）、catch_up（追补金额）、gross（毛额）、offset（抵扣）、
  net（净付）、remaining（期末待抵）。
- totals 含累计 gross、offset、net 和最终 remaining。
- alerts 为数组，无提示时为空。每项含 level、code、message。CRITICAL 对应 STATEMENT_VARIANCE、
  BUYER_VARIANCE 或 SELLER_VARIANCE，WARNING 对应 OPEN_HOLDBACK。

## 资源索引

- `engine.py` 含 CLI、演示、核算与报告。
- `test_engine.py` 含边界、输入和 CLI 回归测试，在当前进程调用 `engine.main()`，不启动子进程。
- `SKILL.md` 含接口、拟议规则和示例。
