---
name: water-nrw-balance-leak
display_name: "供水管网产销差（NRW）IWA 水量平衡表、漏损率与夜间最小流量漏失指数审计器"
version: "1.0.0"
description: "Reconcile annual water volumes, grade ILI and screen DMA night flow increases offline."
description_zh: "对市政或园区管网核对年度产销差、物理漏损和分区夜间净漏量增幅。"
---
# 使用示例

在技能目录执行。将下方 JSON 保存为 UTF-8 的 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，路径 `-` 表示 UTF-8 标准输入。可选 `--format json|md` 默认 md。
输入或参数错误返回 1。成功默认返回 0，带 `--strict-exit` 且有 CRITICAL 返回 2，仅 WARNING 仍返回 0。
演示含正常分区、ILI 警告和疑似爆管。下例无告警，NRW 20%，物理漏损率 15%，ILI 为 A，净漏量 3 m³/h。

```json
{
  "annual": {
    "input_m3": 1000000,
    "billed_metered_m3": 790000,
    "billed_unmetered_m3": 10000,
    "unbilled_authorized_m3": 20000,
    "meter_under_m3": 18000,
    "unauthorized_m3": 12000,
    "real_m3": 150000
  },
  "network": {
    "mains_km": 100,
    "connections": 6000,
    "private_km": 40,
    "pressure_m": 30
  },
  "dmas": [{
    "id": "DMA-01",
    "legitimate_m3h": 2,
    "previous_net_m3h": 3,
    "samples": [
      {"time": "02:00", "flow_m3h": 6},
      {"time": "03:30", "flow_m3h": 5}
    ]
  }],
  "thresholds": {"a_max": 2, "b_max": 4, "c_max": 8, "burst_m3h": 5}
}
```

## 输入约束

结构见上例。仅 thresholds 对象及其中各键可省略，逐键默认值见例，均属 **拟议 / PENDING_POLICY_PARAM**。
拒绝重复键和未知字段。量值为非负普通十进制数或对应字符串，整数部分最多 15 位且无多余前导零，
小数最多 6 位，拒绝指数、布尔值、非有限数。负零归零。

- annual 为同一连续 365 天、同边界的 m³ 数。input_m3 为正系统输入，billed_metered_m3、billed_unmetered_m3 为计费计量、计费未计量，unbilled_authorized_m3 为未计费授权用水。meter_under_m3、unauthorized_m3、real_m3 分别为水表少计、未授权用水、独立填报的物理漏失。
- network 中 mains_km 为干支管总长 Lm（正），connections 为接户数 Nc（正整数），private_km 为私人接户管总长 Lp（可为零），pressure_m 为平均压力水头 P（正，米）。
- dmas 为非空分区数组。id 为 DMA- 后接 1 至 6 位半角数字，按原字符串唯一。legitimate_m3h 为窗口内恒定合法夜用流量，previous_net_m3h 为上夜同口径净漏量。samples 按同日本地 time（00:00 至 23:59，HH:MM）严格递增，flow_m3h 为流入量。流量均为 m³/h。
- thresholds 各值须为正，a_max < b_max < c_max。burst_m3h 为绝对增量阈值。

## 规则及输出

JSON 根含 policy（拟议 / PENDING_POLICY_PARAM）、thresholds（生效值）、disclaimer（辅助工具声明）及下列字段。
所有量值输出普通十进制字符串，百分数、日均 CARL 和 ILI 按 ROUND_HALF_UP 保留六位小数，零统一为 "0"。判断用原始精度。

- balance 含 annual 全部字段，以及 billed_m3（两项计费之和）、authorized_m3（计费加未计费授权）、apparent_m3（少计加未授权）、losses_m3（表观加物理）、accounted_m3（授权加水损）、gap_m3（输入减分项总和）、nrw_m3（输入减计费）。nrw_pct、physical_pct 分别以 NRW、物理漏失除以系统输入再乘 100。
- leakage 含 uarl_l_day = (18×Lm + 0.80×Nc + 25×Lp)×P，carl_l_day = real_m3×1000/365，ili = CARL/UARL，grade 为 A/B/C/D。
- dmas 按输入顺序返回 id、time（最早最低点）、mnf_m3h（窗口最小值）、legitimate_m3h、net_m3h（最小值减合法夜用）、previous_net_m3h、step_m3h（本夜净漏量减上夜）。
- alerts 为数组，每项含 level、code、message，无告警为空数组。Markdown 按风险、水量、指数、分区展示。

|判断|结果|
|---|---|
|gap_m3 = 0 / 正或负|闭合 / CRITICAL BALANCE_MISMATCH，保留冲突原值及推算结果|
|ILI ≤ a_max / 至 b_max 含 / 至 c_max 含 / 更高|A / B / C / D，C 和 D 触发 WARNING HIGH_ILI|
|02:00 ≤ time < 04:00|仅窗口内参与取最小值，无点或合法夜用超过最小值为输入错误|
|step_m3h < burst_m3h / ≥ burst_m3h|无突增 / CRITICAL MNF_BURST|

仅作辅助排查，不构成最终审计结论或爆管确诊。水量冲突时可能出现负产销差或超百分之百的比率，仅供复核。
不校正压力波动、采样疏漏或用户作息变化，无法单凭净漏量拆分背景漏失与爆管漏失。分级和突增阈值均为拟议参数。

## 资源索引

- `engine.py` 离线命令行及脱敏演示
- `test_engine.py` 标准库单元测试与命令行回归
- `SKILL.md` 输入模板和口径说明
