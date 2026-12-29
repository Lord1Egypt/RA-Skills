---
name: sales-commission-clawback
display_name: "销售阶梯提成加速系数、指标达成率、回款挂钩与退单追回（Clawback）精确对账器"
version: "1.0.0"
description: "Reconcile one seller's tiered commission, collections, shared credit and reversals against a proposed payout."
description_zh: "按单人单考核期逐单分档，复核多年合同折算、分单、回款释放、退单追回及拟付差异。"
---
# 销售提成与追回对账

适用于企业销售、订阅合同及渠道协作分单的期末对账。全部费率、权重、门槛、窗口、容限与结算口径均为**拟议 / PENDING_POLICY_PARAM**。仅作辅助对账，不构成最终审计结论或发薪指令。

## 使用示例

在仓库根目录执行。将下方完整 JSON 保存为当前目录的 statement.json 即可使用输入模式。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input statement.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。有效输入通常返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 仍为 0。输入或参数错误返回 1，错误写入标准错误。演示有差异红线，第一条命令返回 2，第二条返回 0。

```json
{
  "rep": "R", "quota": 100000, "floor_pct": 50, "booking_pct": 40,
  "window_days": 90, "year_weights_pct": [100, 50],
  "tiers": [
    {"up_to_pct": 100, "rate_pct": 8},
    {"up_to_pct": 120, "rate_pct": 12},
    {"up_to_pct": null, "rate_pct": 15}
  ],
  "deals": [
    {
      "id": "A", "booked_on": "2025-01-01", "annual_amounts": [100000, 60000],
      "shares": [{"rep": "R", "pct": 100}], "collected": 80000,
      "event": {"kind": "refund", "on": "2025-04-01", "amount": 16000}
    }
  ],
  "proposed": "7497.00"
}
```

该例达成 130%，计提 11900.00，签约释放 4760.00，回款释放 3570.00，第 90 天追回 833.00，应付 7497.00，无预警，返回 0。

## 输入约定

UTF-8 JSON 对象，除 event 外全部必填，拒绝多余字段和重复键。数值可用普通十进制数字或字符串，整数部分最多 18 位，非负，负零归零。禁止布尔、指数、非有限数。金额以元计，最多 2 位小数。百分数用百分点，最多 6 位小数，默认范围 0 至 100。代号区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，仅填脱敏值。

|字段|含义及边界|
|---|---|
|rep / quota / proposed|目标销售代号、正指标额、拟付净额|
|floor_pct / booking_pct|起提门槛、签约释放比例|
|window_days|签约起算的追回天数，0 至 36500，整数写法|
|year_weights_pct|按合同年顺序的折算比例数组，1 至 100 项|
|tiers|1 至 100 档，up_to_pct 为严格递增的正达成率上限，最多 10000，仅末档必须为 null。rate_pct 为非递减实际费率，已含加速效果|
|deals|1 至 1000 单，id 唯一。booked_on 为 YYYY-MM-DD，按日期升序，同日按数组顺序|
|deals[].annual_amounts|按年列原始合同金额，至少一年，不超过权重项数，合计须为正|
|deals[].shares|1 至 1000 项，每项含唯一销售 rep 与正份额 pct，须包含目标销售|
|deals[].collected|事件前累计回款，不超过原合同总额|
|deals[].event|可省略。kind 为 churn 时只另填 on，refund 时另填 on 和正退款额 amount，后者不超过回款。on 与签约日期格式相同且不早于签约|

## 规则与边界

每单有效签约为各年金额按年度权重折算之和乘本人份额。达成率为全期有效签约合计除以指标再乘 100。门槛按未舍入金额交叉相乘判断。退单独立扣回，不回滚档位。

|判断|处理|
|---|---|
|份额合计 ≤ 100% / > 100%|允许未分配份额 / OVER_CREDIT 为 CRITICAL，保留原份额供复核|
|达成率 < 门槛 / ≥ 门槛|BELOW_FLOOR 为 WARNING，全期零提成 / 从首元起分档计提|
|累计恰达档顶 / 超过档顶|截至档顶沿用本档 / 仅超出部分进入下一档|
|事件天数 ≤ 窗口 / > 窗口|含签约日及末日 / OUTSIDE_WINDOW 为 WARNING，追回为零|
|应付减拟付的绝对值 ≤ 0.01 / > 0.01 元|通过 / PAYOUT_VARIANCE 为 CRITICAL|

逐单汇总各档未舍入提成后按 ROUND_HALF_UP 到分。签约释放为计提乘签约比例到分，回款释放为剩余提成乘回款占原合同总额比例到分。追回以两项已释放之和为基数，流失全扣，退款按退款额占原合同总额比例扣至分。应付为已释放减追回。待释放仅展示事件前余额。单期累计快照不追踪历史实付、跨期补扣、多次事件、税费或汇率。

## JSON 输出

所有数值均为无指数十进制字符串，结算金额固定两位，达成率显示六位。其余字段如下。

- 根对象含 policy、disclaimer、rep、quota、floor_pct、booking_pct、window_days、year_weights_pct、tolerance（元）、eligible_bookings、attainment_pct、passed（布尔）、tiers、deals、totals、proposed、variance（应付减拟付）、alerts。
- tiers 每档含 up_to_pct（末档 null）、rate_pct、base（分档基数）、exact_commission（未舍入提成）。
- deals 每单含 id、booked_on、gross（原总额）、weighted（年度折算额）、share_pct、total_share_pct、eligible、collected、event_kind、event_days（无事件时两者为 null）、reversible_amount（窗口内可追回对应合同额）、parts（占用档数组，每项含 base、rate_pct、exact_commission）及以下六项结算金额。
- totals 汇总六项金额 commission（计提）、booking（签约释放）、cash（回款释放）、deferred（待释放）、clawback（追回）、payout（应付）。
- alerts 为数组，每项含 level、code、message，无预警为空数组。

## 资源索引

- `engine.py` 提供离线计算、内置演示及中文 Markdown 报告。
- `test_engine.py` 覆盖边界、输入验证、文档算例与命令行退出码。
