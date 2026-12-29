---
name: pay-gateway-fee-chargeback
display_name: "支付网关（跨境卡组/第三方支付）通道费率泄漏、结算 T+N 对账与拒付率（Chargeback）红线监控器"
version: "1.0.0"
description: "Audit gateway charges, scheduled payouts and monthly dispute ratios offline."
description_zh: "按合同复算支付手续费，核对结算批次与滚动保证金，监控月度拒付笔数和金额占比。"
---
# 支付网关费用与结算核对

适用于商户取得订单台账、网关扣费、到账记录及月度争议汇总后的离线核对。
仅供财务运营辅助核对，不构成最终审计结论。所有阈值及示例参数均为**拟议 / PENDING_POLICY_PARAM**，
不代表任何卡组现行规则。使用前请按合同确认口径。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 的 `input.json`（允许 BOM）。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 二选一，`--format json|md` 默认 json。
输入或参数错误返回 1，错误信息写入标准错误，不输出报告。有效报告默认返回 0，加 `--strict-exit` 时存在 CRITICAL 返回 2，
仅 WARN 或无告警返回 0。演示含正常订单、超收、应返未返、迟付及两级拒付提示。

```json
{
  "as_of": "2026-04-30",
  "rates": [
    {"method":"CARD","network":"NET","mdr_pct":"2","fixed":"0.30",
     "cross_pct":"0.60","fx_pct":"0.40","refund_fee":true}
  ],
  "batches": [
    {"id":"B","trade_date":"2026-04-20","days":2,"hold":"5","release":"1",
     "orders":[
       {"id":"A","method":"CARD","network":"NET","gross":"100","refund":"50",
        "chargeback":"0","cross_border":true,"fx":true,"fee":"3.30","fee_return":"1.65"}
     ],
     "payout":{"date":"2026-04-22","amount":"44.35"}}
  ],
  "months": [
    {"network":"NET","month":"2026-04","prior_count":1000,"prior_volume":"100000",
     "dispute_count":6,"dispute_volume":"500","limit_pct":"0.90"}
  ]
}
```

示例应结 44.35，实际费率 1.650000%，笔数比 0.600000%，金额比 0.500000%，无告警。

## 输入结构

示例列出全部字段，均必填，拒绝重复键和额外字段。每个数组 1 至 100000 项。
标识使用脱敏代号，完整匹配 `[A-Z][A-Z0-9_-]{0,31}`。字段名和字符串值禁止 C0、DEL 和 C1 控制字符。
日期为有效公历日期 YYYY-MM-DD（0001-01-01 至 9999-12-31），月份为 YYYY-MM（0001-01 至 9999-12）。

数值用普通十进制 JSON 数或字符串，完整匹配 `-?[0-9]{1,15}(?:\.[0-9]+)?`。
整数部分最多 15 位，字符串允许前导零，JSON 数须遵守 JSON 语法。禁用指数、正号前缀、布尔和非有限值。
正负零的小数位数不限，先统一为 0 再校验字段精度。例如 `"-0.0000000"` 与 `0.0000000` 作拒付金额时均输出 `"0.00"`。
非零值最多六位小数，尾随零计入字段精度。金额同一结算币种，最多两位小数，笔数和天数不得含小数部分（零值除外）。
除到账额可为负（净扣款）外均非负。

- `as_of` 为核对日终。按交易日预建 `batches`，每个批次 `id` 唯一。
  `trade_date` 不晚于核对日，`days` 为 0 至 3650 个自然日。
  应结日 `due_date = trade_date + days` 最晚为 9999-12-31，超出即为输入错误（返回 1），未到账时同样适用。
  留存 `hold` 不超过批次销售额，
  `release` 可来自历史留存。未到账填 `payout: null`，已到账提供交易日至核对日内的 `date` 和 `amount`。
- `rates` 按支付方式 `method` 和卡组 `network` 唯一匹配。
  `mdr_pct,cross_pct,fx_pct` 分别为基础、跨境和换汇百分数（0 至 100，最多六位小数，2 表示 2%），
  `fixed` 为每笔固定费，`refund_fee` 为是否按退款比例返还全部费项的布尔值。
- 批次内 `orders` 的 `id` 跨批唯一，`method,network` 必须命中费率。
  `gross` 为正，退款 `refund` 与拒付 `chargeback` 合计不超过销售额。
  `cross_border,fx` 为独立布尔标志。实返 `fee_return` 不超过原扣 `fee`，无退款时必须为零。
- `months` 为独立汇总，按 `network,month` 唯一，最晚为核对月。
  `prior_count,prior_volume` 为紧邻上月正交易笔数与销售金额，`dispute_count,dispute_volume`
  为本月拒付笔数与金额。笔数和金额同时为零或每笔平均至少一分。跨期拒付比可超过 100%。
  `limit_pct` 每行指定 0.90 或 1.00（最多两位小数）。

## 核对规则与边界

各比例费按原销售额分别计算，跨境与换汇仅在对应标志为真时计入。
精确相加并加固定费后 ROUND_HALF_UP 到分。可返费时用已舍入应扣乘退款额除以销售额，再舍入到分。
实际费率为（实扣 − 实返）÷ 原销售额 × 100，批次按合计额计算。
拒付笔数比与金额比分别以对应上月数据为分母，独立按精确交叉乘积判级，百分数显示六位。

|条件|级别与代码|
|---|---|
|原扣或净扣超过对应应扣，差额 > 0.01|CRITICAL OVERCHARGE，等于或小于容差不触发该项|
|实返 < 应返|CRITICAL FEE_NOT_RETURNED，可与超收并存|
|核对日 ≥ 交易日 + N，仍无到账|CRITICAL MISSING，未到期不报|
|到账日 > 应结日|CRITICAL DELAYED，当日或提前不报|
|实收 −（销售 − 退款 − 拒付 − 实际净手续费 − 留存 + 释放）非零|CRITICAL PAYOUT_MISMATCH|
|任一比例 < 0.65%|该项无告警|
|0.65% ≤ 比例 < 指定监控线|WARN COUNT 或 VOLUME|
|比例 ≥ 指定监控线|CRITICAL COUNT 或 VOLUME|

## JSON 输出

金额与百分数均为定点字符串，金额两位，未舍入的费项保留计算精度。实际费率和拒付比保留六位小数，
预警线与监控线保留两位小数。笔数为整数字符串。
Markdown 按风险、批次、月度展示。

- 顶层 `title,as_of,policy,disclaimer,tolerance,warning_pct,batches,months,alerts`。
  `policy` 统一标记全部阈值，`tolerance` 为超收容差，`warning_pct` 为拒付预警线。
- `batches[]` 含 `id,due_date,paid_date,gross,refunds,chargebacks,gateway_fees,hold,release,expected_payout,actual_payout,difference,effective_pct,orders`。
  未到账时 `paid_date,actual_payout,difference` 为 null。
- `orders[]` 含 `id,method,network,gross,refund,chargeback,mdr,cross,fx_spread,fixed,expected_fee,fee,expected_return,fee_return,variance,effective_pct`。
  三个比例费项为金额，`variance` 为实际净扣减合同净扣。
- `months[]` 保留输入行全部字段并增加 `count_pct,volume_pct`。
- `alerts[]` 含 `level,code,ref,message`，定位订单、批次或卡组/月，无告警为空数组。

仅核对输入覆盖范围。需预先关联订单与网关明细，合并同批到账。未录入的应结批次无法识别。
不推断节假日、汇率、保证金期初余额或释放资格，不从批次反推月度数据，不做银行日记账勾兑。

## 资源索引

- `engine.py` 离线计算与报告
- `test_engine.py` 边界、异常和 CLI 回归测试
