---
name: ab-test-srm-power-checker
display_name: "A/B 实验样本量规划、SRM 分流比例失衡卡方检验与统计功效确定性核验器"
version: "1.0.0"
description: "Plan fixed-horizon experiments and audit allocation, power targets and two-sided comparisons offline."
description_zh: "按分流占比规划样本量与天数，核验 SRM、功效目标、提前读数和多重比较。"
---
# 使用示例

在仓库根目录运行，Python 3.10+，仅使用标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "metric": "conversion", "baseline": "0.10", "mde": "0.02",
  "daily_traffic": 1000, "elapsed_days": 10,
  "variants": [
    {"id": "A", "share": "0.5", "n": 5000, "conversions": 500},
    {"id": "B", "share": "0.5", "n": 5000, "conversions": 600}
  ]
}
```

示例每组需 3841，需 8 天，SRM p 为 1，提升 20%，状态 OK。
`--input 路径` 与 `--demo` 必选其一。可选 `--format json|md` 默认 json。
`--strict-exit` 使 CRITICAL 返回 2，其余有效报告返回 0。输入或参数错误返回 1。用 `-h` 或 `--help` 查看帮助。

## 输入约定

UTF-8 JSON 对象，拒绝重复键、多余字段、布尔数值、非有限数和 null。
计数为 JSON 整数，范围 0 至 10^12。其他数值允许 JSON 数字或普通十进制字符串，
绝对值最多 10^12，最多 12 位小数，数字的十进制指数限 ±12，字符串整数部分最多 13 位。

|字段|要求|
|---|---|
|metric|必填 conversion 或 continuous|
|baseline|必填正数，分别表示基线转化率或共同规划方差|
|mde|必填正数，原单位绝对上升量，转化率要求 baseline + mde ≤ 1|
|daily_traffic|必填，全实验每日正计数|
|variants|必填，2 至 64 个对象，第一组为对照|
|alpha / power|可选，双侧族错误率 [0.000000000001, 0.5] 默认 0.05，目标功效 [0.5, 0.999999999999] 默认 0.80|
|adjustment|可选 holm（默认）或 bonferroni|
|planned_days|可选正计数，默认取 required_days|
|elapsed_days|已过天数，非负计数，有指标时必填，只有 n 时可选，无 n 时禁用。允许超过计划|

各组字段须一致。必填唯一且区分大小写的 id（ASCII 字母开头，后接字母、数字、下划线，总长最多 32，保留 NaN、Inf、Infinity 及大小写变体）和正占比 share，合计严格为 1。
只规划时省略观测字段。仅查分流时加 n（组样本计数，合计须正）。
读取指标时再加以下对应字段。

- conversion 要求 n ≥ 1，conversions 为 0 至 n 的计数。
- continuous 要求 n ≥ 2，mean 为可带符号均值，variance 为非负样本方差。

## 规则及边界

所有策略参数、默认值及告警阈值均为 **拟议 / PENDING_POLICY_PARAM**。

对照与每个实验组分别取占比 s、t，差值目标 d = mde，比较数 m = 组数减一。
规划统一采用保守的 Bonferroni 门槛，取标准正态分位数 A = Φ⁻¹(1−alpha/(2m))、B = Φ⁻¹(power)。
每对所需总流量为 ((A√V₀+B√V₁)/d)²。

- 转化率取 p = baseline，q = p+d，u = (sp+tq)/(s+t)。V₀ = u(1−u)(1/s+1/t)，V₁ = p(1−p)/s+q(1−q)/t。
- 连续指标 V₀ = V₁ = baseline × (1/s+1/t)。
- 取最大总流量乘各自占比向上取整，每组至少 2。各组所需样本除以该组日流量向上取整，最大值为所需天数。
- Pearson χ² = Σ(n−E)²/E，E = 总样本 × share。自由度 m，右尾 Q(m/2, χ²/2) 用级数或连分式求值。
- 差值为实验减对照，提升为差值除以对照均值乘 100。标准误 SE = √Σ(组方差/n)，转化用各组观测率 r(1−r)。z = 差值/SE，双侧 p = Q(1/2,z²/2)。未校正的差值区间为差值 ± Φ⁻¹(0.975)SE。
- Bonferroni 将 p 乘 m。Holm 按 p 升序乘剩余比较数再取前缀最大值。两者均封顶 1，无法检验项按 1 参与排序。

|条件|结果|
|---|---|
|SRM p < 0.001|CRITICAL / SRM，实验读数无效，排查分流及埋点。等于或高于不触发|
|任一 E < 5|WARN / SPARSE|
|计划天数 < 所需天数|WARN / SHORT_PLAN|
|任一 n < 该组目标|WARN / UNDERPOWERED|
|有指标且已过天数 < 计划天数或有指标且样本未齐|WARN / PEEKING|
|SE = 0|WARN / ZERO_SE，该项不判显著|
|有效校正 p ≤ alpha|数值显著，超过则不显著。严重告警优先于数值结论|

## JSON 输出

- title、policy、disclaimer、status（OK / WARN / CRITICAL，取最高等级）。
- metric、baseline、mde、daily_traffic、alpha、power、adjustment、srm_threshold、required_days、planned_days、elapsed_days（缺省为 null）。
- variants 数组含 id、share、required_n、n、expected_n、mean（观测率或均值），未观测值为 null。
- srm 为 null 或含 chi_square、df、p 的对象。
- comparisons 数组无读数时为空。每项含 id、difference、lift_pct（对照为零时 null）、se、z、ci95（上下界数组）、p、adjusted_p、significant（布尔）。SE 为零时 z、ci95、p、adjusted_p 为 null。
- alerts 数组每项含 level、code、message。计数、天数和 df 为整数，期望数及其他计算量为定点字符串，最多 20 位有效数字，ROUND_HALF_UP。p 低于 10⁻⁶⁰ 时输出带 < 的十进制上界。判定使用显示舍入前的值。

## 局限与资源

本工具仅辅助核验，不构成最终审计结论。假设独立随机分流、稳定流量和固定终点。
样本下限针对上述正态近似公式。功效核验依据预设 MDE 的样本达标情况，不估计事后功效。
小样本、稀疏转化、聚类或反复查看时近似可能失准。单次快照不能还原查看历史或定位 SRM 根因。

## 资源索引

- `engine.py` 离线命令行引擎与脱敏演示。
- `test_engine.py` 单元测试、文档示例与命令行验证。
