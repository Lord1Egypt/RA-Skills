---
name: enterprise-license-trueup
display_name: "企业软件许可证合规审计、年度 True-Up 补差罚款测算与闲置席位（Shelfware）核销器"
version: "1.0.0"
description: "Reconcile commercial software usage, estimate true-up liabilities and review idle seats and opt-out dates."
description_zh: "核对企业软件授权，测算年度补差、罚款和追溯维护费，识别闲置席位及退订风险。"
---
# 企业软件许可证年度核对

适用于年度 True-Up、供应商审计准备和自动续约前复核。仅供辅助测算，不构成最终审计结论。
全部费率、单价、倍数、期限与阈值均为**拟议 / PENDING_POLICY_PARAM**，以经核对的合同和遥测为准。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json 后可运行第三条命令。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--input` 只能指定一次，即使路径相同，重复指定也返回 1，不读取文件、不输出报告。
`--format json|md` 默认 md。
成功返回 0，加 `--strict-exit` 且存在 CRITICAL 时返回 2。参数、文件或数据错误返回 1，错误写入标准错误。
`-h` 或 `--help` 查看帮助。

```json
{
  "as_of": "2026-04-01",
  "contracts": [
    {
      "id": "Pool",
      "metric": "concurrent_peak",
      "entitled": 10,
      "peak": 12,
      "unit_price": "250.00",
      "penalty_multiplier": "1.5",
      "maintenance_pct": 18,
      "back_months": 6,
      "opt_out_date": "2026-05-01"
    }
  ]
}
```

此例超额 2，补差 500.00 元，罚款 250.00 元，追溯维护费 45.00 元，负债 795.00 元，退订剩余 30 天。两条 CRITICAL，严格模式返回 2。

## 输入约定

UTF-8 JSON 对象（可带 BOM）必填审计日 as_of 和非空合同数组 contracts。日期为有效日历日 YYYY-MM-DD。
输入路径、JSON 字段名和字符串值均禁止 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。字符串外允许标准 JSON 空白。
拒绝重复键、多余字段。仅用脱敏 id，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，合同全局唯一，席位在合同内唯一，区分大小写。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 15 位，小数部分可省略或为 1 至 6 位，非负且 ≤ 999999999999999。
负零归零，拒绝布尔值和非有限数。JSON 数字和十进制字符串均禁止科学计数法（e 或 E）。金额统一为元。

每份合同必填 id、metric、授权量 entitled 和下表对应字段。除按量外授权量须为整数。

|metric|附加必填字段|实际量|
|---|---|---|
|named_user|seats、downgrade_saving、reclaim_saving、unit_price|全部已分配席位数，含闲置|
|concurrent_peak|peak、unit_price|审计期峰值并发整数 peak|
|per_core|cores、core_factor、cluster_factor、unit_price|整数核数或 vCPU 数 cores × 虚拟化核系数 × 集群系数，两系数均须正，保留精确折算量|
|consumption_tier|usage、tiers|审计期用量 usage，可含小数|

- seats 为可空数组，每项必填 id、assigned 分配日、last_active 最后活跃日。仅从未活跃时填 null，此时从分配日起算。分配日 ≤ 计时起点 ≤ 审计日。
- downgrade_saving 和 reclaim_saving 分别为每席降级及回收年节省，后者须 ≥ 前者。
- unit_price 为每单位补差价。tiers 为非空数组，每项必填 up_to 和 unit_price。up_to 表示累计超额上限，从正数严格递增，仅末档必须为 null，表示无上限。

|合同可选字段|默认|含义|
|---|---|---|
|penalty_multiplier|1|含本金倍数，≥ 1|
|maintenance_pct|0|年维护百分数，0 至 100|
|back_months|0|追溯整月数|
|opt_out_date|省略|已核定的自动续约退订截止日，省略时不检查|

## 规则与边界

|条件|结果|
|---|---|
|实际量 ≤ 授权量|超额为零|
|实际量 > 授权量|CRITICAL / OVER_DEPLOYMENT，即使单价为零|
|闲置 < 60 天|不建议核销|
|闲置 60 至 89 天|DOWNGRADE 降级|
|闲置 ≥ 90 天|RECLAIM 回收，不重复计降级|
|存在闲置建议|每合同一条 WARNING / SHELFWARE|
|截止日减审计日 ≤ 30 天，含逾期|CRITICAL / OPT_OUT|
|剩余 > 30 天|无期限预警|

超额为实际减授权与零的较大值。补差本金为超额乘单价，按量时按超额所在各档分别乘价累加，恰好到上限不进入下一档。
罚款为原始本金 × (含本金倍数 − 1)，追溯维护费为原始本金 × 年维护百分数 × 追溯月数 ÷ 1200。
每合同本金、罚款、维护费各自按 ROUND_HALF_UP 舍入至分后相加为负债。年节省按席位建议合计后舍入至分。跨合同汇总已舍入金额。
潜在节省假定建议可执行，不抵扣当前负债。工具不执行回收，不核验遥测完整性、授权跨池共享、整核进位或实际审计条款，不处理开源依赖或云资源调度。

## Markdown 输出

报告列出金额汇总、风险提示、授权与费用核对表、条款与闲置席位建议。所有合同和席位 id 均用行内代码标记，渲染后保留下划线等原始字符。例如 `A-_B_` 与 `A-B` 代表两个不同的席位。

## JSON 输出

数值均为定点字符串，金额两位小数。数组按输入及检查顺序返回。

- 根对象含 as_of、policy（拟议标签）、disclaimer（辅助工具声明）、thresholds、contracts、totals、alerts。
- thresholds 含 downgrade_days、reclaim_days、opt_out_days，分别为 60、90、30。
- totals 含 true_up（补差）、penalty（罚款）、maintenance（追溯维护）、liability（负债）、annual_savings（年节省）。
- contracts 每项含上述五个金额字段，以及 id、metric、entitled、actual（实际量）、excess（超额）、penalty_multiplier、maintenance_pct、back_months、idle_seats、opt_out_date、days_to_opt_out（剩余天数，负值为逾期）。未提供截止日时最后两项为 null。
- idle_seats 每项含 id、inactive_days、action，非实名或无建议时为空数组。
- alerts 每项含 contract_id、level、code、message，等级和代码见边界表，无预警为空数组。

## 资源索引

- `engine.py` 提供离线 CLI 与脱敏演示。
- `test_engine.py` 覆盖规则边界、文档示例与命令行回归。
