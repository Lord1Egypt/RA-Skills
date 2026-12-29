---
name: wind-wake-weibull-om-audit
display_name: "风电场风机尾流折损（Wake Loss）、威布尔风速容量因子与运维可利用率质保核算器"
version: "1.0.0"
description: "Estimate wind farm AEP and check turbine availability and warranted bin power offline."
description_zh: "用威布尔风速分箱复核净发电量、尾流损失、单机运维质保与功率偏差。"
---
# 风电场发电量与运维质保核算

适用于同型机组发电量评估、SCADA 状态台账及功率曲线质保复核。Python 3.10+，仅标准库，离线只读。
所有质保线、损失率及场景参数均为拟议 / PENDING_POLICY_PARAM。仅作辅助测算，不构成最终审计结论或违约金认定。

## 使用示例

在技能目录执行，第二条演示命令预期返回 2。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input case.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 和 `--input <path.json>`。可选 `--format json|md` 默认 md。

|结果|默认退出码|加 `--strict-exit`|输出|
|---|---:|---:|---|
|无预警或仅有 WARNING|0|0|标准输出完整报告|
|报告含 CRITICAL|0|2|标准输出完整报告|
|日志电量与状态或区间容量冲突|1|2|仅标准错误，无报告|
|其他输入错误、文件读取失败或参数错误|1|1|仅标准错误，无报告|

将以下 UTF-8 JSON 保存为 case.json。示例应得 TBA 97%、PBA 98%、功率不足 5%，无预警。

```json
{
  "k": 2, "c": 8, "rated_mw": 4, "uncertainty_pct": 10,
  "loss_pct": {"wake": 8, "electrical": 2, "icing_soiling": 1, "environmental": 3, "availability": 2},
  "policy": {"tba_pct": 97, "pba_pct": 98, "shortfall_pct": 5},
  "curve": [{"low": 3, "high": 12, "mw": 1}, {"low": 12, "high": 25, "mw": 4}],
  "turbines": [{
    "id": "WT-A",
    "logs": [
      {"start_h": 0, "end_h": 97, "status": "RUN", "actual_mwh": 196, "lost_oem_mwh": 0},
      {"start_h": 97, "end_h": 100, "status": "OEM", "actual_mwh": 0, "lost_oem_mwh": 4},
      {"start_h": 100, "end_h": 102, "status": "GRID", "actual_mwh": 0, "lost_oem_mwh": 0}
    ],
    "samples": [{"speed": 12, "mw": "3.8"}]
  }]
}
```

## 输入约束

示例即完整字段集。仅 policy 及其三个子项可省略，逐项默认值同示例。拒绝重复键及未知字段，数组均非空。
数值字段接受 JSON 数字或十进制字符串，整数部分 1–18 位，小数部分如有则为 1–12 位，均用 ASCII 数字。
非负，上限为 `999999999999999999.999999999999`，负零按零处理。拒绝科学计数法（含带引号的数字）、布尔、数值字符串中的空白及非有限值。百分数均为 0–100。
字段名及字符串值均不得含控制字符（U+0000–U+001F、U+007F–U+009F）。

- k 为形状参数 (0,20]，c 为尺度 (0,100] m/s，rated_mw 为单机正额定功率。uncertainty_pct 为净电量相对标准差。
- curve 每箱 [low,high) 在 0–100 m/s，严格正宽，升序不重叠。mw 为箱内恒定质保功率，至少一箱为正。未覆盖风速发电按零计。所有功率均不得超过额定。
- turbines 每台计入装机一次，id 为 1–64 位 ASCII 字母、数字、下划线或连字符，区分大小写且唯一。
- logs 用从 0 开始连续无重叠的相对小时区间 [start_h,end_h)，时长为正。仅 RUN 可填非零 actual_mwh，仅 OEM 全停可填非零 lost_oem_mwh。GRID 电网及 FORCE_MAJEURE 不可抗力均剔除，两电量须为零。每段 actual_mwh + lost_oem_mwh ≤ (end_h − start_h) × rated_mw。电量与状态不符或超过该上限均为电量冲突。未知状态、时间区间错误、负数或数值格式错误属于普通输入错误。
- samples 为每台待查风箱的代表风速 speed（m/s）及箱均实测功率 mw，必须命中曲线且每箱至多一条。

## 算法与边界

对威布尔密度逐箱积分，概率为 S(low)−S(high)，S(v)=exp(−exp(k×ln(v/c)))，S(0)=1。
毛电量为各箱概率乘功率之和乘台数乘 8760 h。依次按尾流、电气、覆冰污损、环保限发、可利用率损失乘 (1−损失率/100)。
净容量因子为净电量除以额定满发年电量。预测损失与实绩日志独立，避免重复扣减。
假设年净电量服从正态分布，P50 取净电量，P75、P90 分别减去约 0.67449、1.28155 个标准差，下限零。未模拟逐时尾流、部分降载归责、电价或度电成本。

|单机指标|低于拟议阈值|等于|高于|
|---|---|---|---|
|TBA = 运行时长 / (运行 + OEM 时长)，97%|CRITICAL|通过|通过|
|PBA = 实发 / (实发 + OEM 损失)，98%|CRITICAL|通过|通过|
|不足率 = max(0,质保−实测) / 质保，5%|通过|通过|WARNING|

按未舍入交叉乘积比较。可利用率分母为零时提示 WARNING，质保功率为零时不足率不适用且不标记。
Markdown 的机组标题和预警列表用行内代码保留原始 ID。报告数值四舍五入至最多 12 位小数，显示值与阈值相等时仍可能触发预警。
例如仅将示例中 OEM 的 lost_oem_mwh 改为 `"4.000000000001"`，PBA 显示为 98%，实际低于 98%，触发 PBA_BREACH。

## JSON 输出

Decimal 工作精度 80 位，输出数值为最多 12 位小数的定点字符串，ROUND_HALF_UP，去尾零。不可算比率为 null。

- 顶层 title、policy_status、disclaimer、policy（补齐默认值）、aep、turbines、alerts。
- aep 含 k、c、rated_mw、turbine_count、uncertainty_pct、bins（每项 low、high、mw、probability，概率按 0–1）、gross_mwh、stages（每项 stage 对应 loss_pct 输入键、loss_pct、remaining_mwh）、net_mwh、net_cf_pct、p50_mwh、p75_mwh、p90_mwh。
- turbines 每项含 id、availability（run_h、oem_h、grid_h、force_h、actual_mwh、lost_oem_mwh、tba_pct、pba_pct）、checks（每项 speed、measured_mw、warranted_mw、shortfall_pct、布尔 flagged）。
- alerts 每项含 id、level、code、message。TBA_BREACH、PBA_BREACH 为 CRITICAL 拟议违约金复核，TBA_UNDEFINED、PBA_UNDEFINED、POWER_SHORTFALL 为 WARNING。无预警为空数组。

## 资源索引

- `engine.py` 提供命令行、内置脱敏样例和中文报告。
- `test_engine.py` 验证公式、输入、文档样例和退出码。
