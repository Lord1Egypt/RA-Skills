---
name: power-transformer-pf-calc
display_name: "工业与园区配电变压器负载率、三相不平衡及无功功率因数（cosφ）力调电费奖惩核算器"
version: "1.0.0"
description: "Audit monthly transformer loading, losses, current imbalance, proposed tariff adjustments and capacitor sizing offline."
description_zh: "逐台估算峰均负载、损耗、三相电流偏差、月度力调奖惩及最低无功补偿量。"
---
# 配电月度核算

适用于月度能耗复盘、三相负荷筛查和补偿方案初估。仅供辅助估算，非最终审计、结算或电气设计签章依据。
所有阈值、经济区间和奖惩参数均为**拟议 / PENDING_POLICY_PARAM**，不代表法定限值或实际供电费率。

## 使用示例

Python 3.10+，在技能目录执行。将下列 JSON 保存为 `month.json`。

```json
{
  "policy": {"target_pf": "0.90"},
  "transformers": [{
    "id": "T-A", "rated_kva": 1000, "peak_kw": 640, "peak_kvar": 480,
    "hours": 600, "active_kwh": 240000, "reactive_kvarh": 180000,
    "iron_kw": 1, "rated_copper_kw": 10, "base_yuan": "10000.00",
    "currents_a": [100, 90, 85]
  }]
}
```

```text
python -X utf8 engine.py --input month.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例峰值 80%，月均 50%，总损耗 2100 kWh，极差率 15%，月 cosφ 0.8，加收 500.00 元，仅 LOW_PF 预警，退出 0。
`--demo` 和 `--input 路径` 必选其一。可选 `--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。
输入错误返回 1，错误写入标准错误。成功默认返回 0，加 `--strict-exit` 时含 CRITICAL 返回 2（演示即此情形）。

## 输入

UTF-8 JSON 对象，仅含必填 transformers（1 至 1000 个独立计费单元的数组）和可选 policy 对象。
拒绝重复键、未知字段、布尔数、非有限数。数值为 JSON 数或普通十进制字符串（整数部分 1 至 13 位，可带负号），
范围 0 至 1000000000000，最多六位小数，base_yuan 最多两位。负零归零。

每个单元以下字段全部必填，同一月同一口径，仅支持感性负荷。

|字段|含义与边界|
|---|---|
|id|唯一脱敏编号，匹配 `[A-Z][A-Z0-9_-]{0,31}`|
|rated_kva|额定容量，正数|
|peak_kw、peak_kvar|视在功率峰值时同步有功、无功，峰值不得低于月均视在功率|
|hours|月带电小时，0 < hours ≤ 744|
|active_kwh、reactive_kvarh|有功电量 A > 0，无功电量 Q ≥ 0|
|iron_kw、rated_copper_kw|空载铁损、额定铜损功率|
|currents_a|同一时刻三相电流数组，恰好三个安培值，不能全零|
|base_yuan|参与力调的月度基数，元|

policy 可任选下表字段覆盖。区间外本身不报警，同一工况采用最高适用等级。

|字段|默认值|规则|
|---|---|---|
|low_pct|25|月均严格低于时 WARN UNDERLOAD|
|zone_min_pct、zone_max_pct|40、80|峰均分别判断，含两端|
|high_pct|85|严格超过至额定上限（含）为 CRITICAL，PEAK_HIGH 或 AVG_HIGH|
|overload_pct|100|固定，严格超过为 CRITICAL，PEAK_OVERLOAD 或 AVG_OVERLOAD|
|warn_pct、critical_pct|15、25|极差率严格超过前者 WARN，严格超过后者 CRITICAL，代码 UNBALANCE|
|target_pf|0.90|大于 0 且不超过 1，低于目标 WARN LOW_PF，等于无奖惩|
|penalty_pct、bonus_pct|0.5、0.1|各在 [0,1]，每差 0.01 对基数加收或减收的百分数，连续线性折算|

要求 0 < low_pct ≤ zone_min_pct < zone_max_pct ≤ high_pct < overload_pct = 100，
0 ≤ warn_pct < critical_pct ≤ 100。判断用未舍入量。

## JSON 输出与算法

根字段为 policy_status（拟议标记）、disclaimer（限制）、policy（生效参数）、transformers（按输入顺序）、alerts（可空数组）。
每条提示含 id、level（WARN 或 CRITICAL）、code、message。数值输出均为定点字符串，参数保留有效输入精度，
金额两位，其余计算值六位，ROUND_HALF_UP，最低容量向上取足。每台输出如下。

|字段|计算口径|
|---|---|
|id|输入编号|
|peak_kva、avg_kva|峰值 √(peak_kw² + peak_kvar²)，月均 √(A² + Q²) / hours|
|peak_pct、avg_pct|各自视在功率 / rated_kva × 100|
|peak_in_zone、avg_in_zone|是否在经济区间，布尔值|
|iron_kwh、copper_kwh、loss_kwh|铁损功率 × hours，额定铜损功率 × 月均负载率小数² × hours，两者合计|
|unbalance_pct、mean_deviation_pct|100 × (最大相 − 最小相) / 最大相，100 × 最大绝对均值偏差 / 三相均值|
|pf|月 cosφ = A / √(A² + Q²)|
|adjustment_pct|100 × (目标 − pf) × 对应费率，正罚负奖|
|adjustment_yuan、adjusted_yuan|基数 × 未舍入调整百分数 / 100 取到分，基数加该金额|
|capacitor_kvar|取 P = A / hours，t = target_pf，max(0, P × (Q/A − √(1−t²)/t))|

均值偏差仅作 IEC 偏差口径参考，不推算负序分量。月均由电量等效，无法证明长期轻载，负荷波动可能使铜损低估。
补偿量假设负荷恒定，未考虑谐波、投切级差及过补偿。实际选型和计费需现场复核及适用费率表。

## 资源索引

- `engine.py` 离线命令行与演示数据
- `test_engine.py` 标准库单元测试及命令行回归
