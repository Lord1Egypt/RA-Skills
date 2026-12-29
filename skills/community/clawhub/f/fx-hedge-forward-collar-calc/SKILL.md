---
name: fx-hedge-forward-collar-calc
display_name: "跨境外贸外汇套期保值（远期锁汇/期权领口 Collar）盈亏平衡与敞口汇兑敏感性测算器"
version: "1.0.0"
description: "Net FX flows by tenor, compare forward and collar cash flows and stress trade margins."
description_zh: "按外币与期限汇总收付，检查覆盖率，比较到期本币净流入并测算毛利归零汇率。"
---
# 外汇敞口与套保测算

适用于资金部门核对到期收付、识别超额或不足套保、检查进出口订单毛利。
仅供企业资金风险辅助测算，不构成投资或衍生品建议，不能替代最终审计。

## 使用示例

在本目录用 Python 3.10+ 运行。互斥必选 `--demo` 或 `--input 路径`，
可选 `--format json|md`（默认 md）及 `--strict-exit`。
仅当 `--input` 的原始参数恰为 `-` 时读取标准输入。`./-`、Windows 下的 `.\-` 和绝对路径均读取指定文件，
即使标准输入有数据也不会改用它。路径不得含控制字符（C0、DEL、C1）。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input case.json --format json --strict-exit
```

case.json 示例（UTF-8，可带 BOM）

```json
{
  "base": "CNY",
  "policy": {"min_pct": 50, "max_pct": 80},
  "buckets": [{
    "currency": "USD", "days": 90,
    "spot": "7", "forward": "7.03", "floor": "6.8", "cap": "7.3",
    "side": "SELL", "hedge": 48000,
    "flows": [
      {"id": "R1", "kind": "AR", "amount": 100000, "local": 600000},
      {"id": "P1", "kind": "AP", "amount": 15000, "local": 120000},
      {"id": "D1", "kind": "DEBT", "amount": 5000}
    ]
  }]
}
```

示例自然对冲 20%，净敞口 80000，覆盖率 60%，远期点差收益 1440，严重预警 0 条。
演示另含进口压力亏损和覆盖不足。有效输入默认退出 0，严格模式遇任一 CRITICAL 退出 2，
输入或参数错误退出 1 并写标准错误。

## 输入约束

除 policy 外按示例必填，拒绝重复键、额外字段及字段名或字符串值中的控制字符（C0、DEL、C1）。
金额、报价及百分数须非负，不接受布尔值。百分数按百分点输入。

- 不带引号的 JSON 数值允许科学计数法，须能表示为有限 Decimal。展开指数后整数部分最多 15 位，
  小数最多 8 位（含末尾零）。零的整数部分按 1 位计。允许零的字段中，`0e15`、`-0e15` 和 `0` 均输出 `"0"`，
  `0e-9` 超出小数位限制。
- 十进制字符串须完整匹配 `-?[0-9]{1,15}(?:\.[0-9]{1,8})?`，整数位包括前导零。不接受 `"0e15"` 等指数形式。

- base 与 currency 为不同的三位大写英文字母代码。buckets 为 1 至 1000 个不重复的外币与期限组合。
  days 限 JSON 整数 30、60、90、180、365，不接受小数点、指数或引号。输入顺序不限，同一外币 spot 必须一致。
- spot、forward 为即期与远期全价，floor、cap 为领口下限与上限，均为正数，floor < cap。
  统一按每单位外币折合本币报价。side 为 SELL 卖外币或 BUY 买外币，hedge 为两种备选方案共用的外币名义额，可为零。
- flows 每组 1 至 1000 笔。id 全局唯一，1 至 32 位，英文字母开头，后续限英文字母、数字、下划线和短横线。
  amount 为正外币金额。kind 为 AR（出口应收，local 为本币成本）、AP（进口应付，local 为本币收入）
  或 DEBT（债务支出，禁止 local）。local 必须为正。
- policy 为拟议 / PENDING_POLICY_PARAM，默认 min_pct=50、max_pct=80，满足 0 ≤ min_pct ≤ max_pct ≤ 100。

## JSON 输出与规则

顶层 base、policy（tag、min_pct、max_pct）、disclaimer、critical_count（严重预警总数）及按币种、天数升序的 buckets。
除 days、shock_pct、critical_count 为整数外，数值均为定点字符串，零为 "0"。
Decimal 精度 90，除法比值保留至多 24 位小数，ROUND_HALF_UP，判定使用未舍入金额。

每组回显 currency、days、spot、forward、floor、cap、side、hedge，另含

- ar、ap、debt 为各类外币合计。令 I=ar、O=ap+debt。natural_pct=100×min(I,O)/max(I,O)，
  net=I−O。令 H 为 SELL 正、BUY 负的名义额，residual=net−H 为远期后敞口。
  coverage_pct=100×hedge/|net|，净额为零时为 null。
- points=forward−spot，carry=H×points（本币，正收益负成本）。
  annual_carry_pct=方向符号×points×365×100/(spot×days)，SELL 正号、BUY 负号，为单位报价单利年化，即使名义额为零也展示。
- grid 有 21 行，shock_pct 从 −10 到 +10 步长 1，rate=spot×(1+shock_pct/100)。
  unhedged=net×rate，forward=unhedged+H×(远期全价−rate)，
  collar=unhedged+H×(限制在 [floor,cap] 内的 rate−rate)。三者为到期本币净流入，负值为支出。
- margins 按输入顺序回显贸易流水 id、kind、amount、local。break_even=local/amount（原始分子分母给出精确值）。
  spot_margin 为 AR 的 amount×spot−local 或 AP 的 local−amount×spot。
  worst_margin 为 AR 下跌 10% 或 AP 上涨 10% 时的未套保毛利。债务不计毛利。
- alerts 每项含 level（CRITICAL）、code、message、flow_id（毛利预警为流水 id，其余为 null）。

Markdown 毛利表与毛利预警均用行内代码显示流水 id，保留下划线等原始字符。例如 `A-_B_` 与 `A-B` 显示为不同流水。
无关联流水的预警省略 id。

|判定条件|结果|
|---|---|
|净额与 H 异号|WRONG_SIDE，优先于覆盖区间判断|
|净额为零且有头寸，或覆盖率高于上限|OVER_HEDGED|
|非零净额覆盖率低于下限|UNDER_HEDGED|
|覆盖率在闭区间内，或零净额无头寸|无覆盖预警|
|逐笔 worst_margin ≤ 0，包括刚好保本|MARGIN_EROSION|
|逐笔 worst_margin > 0|无毛利预警|

各组独立，不跨币种或期限抵消。假设持有至到期、领口净权利金为零，未验证市场可成交性或期权价格，
未计手续费、贴现、税费及违约风险。毛利独立压力测试不分摊组合套保损益。

## 资源索引

- `engine.py` 提供离线 CLI 与演示。
- `test_engine.py` 提供标准库 unittest 回归测试。
