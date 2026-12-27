---
name: cloud-finops-idle-rightsize
display_name: "政企多云/GPU 算力资源闲置识别、规格降配（Right-Sizing）与包年包月预留实例省钱测算器"
version: "1.0.0"
description: "Classify cloud and GPU utilization, flag orphaned assets, and estimate right-sizing savings and commitment payback offline."
description_zh: "基于脱敏 P95 和月费用定位闲置、降配候选及饱和风险，核算降配节省和预留方案回本月份。"
examples_zh:
  - "检查多云 GPU 实例是否闲置，列出需要复核的磁盘、公网 IP 和快照。"
  - "按降配报价测算月省和年省，比较预付方案能否在承诺期内回本。"
---

# 政企多云/GPU 算力资源闲置识别、规格降配（Right-Sizing）与包年包月预留实例省钱测算器

适用于月度账单复核、规格调整评审及预留实例或 Savings Plan 比价。
仅供辅助测算，不构成最终审计结论。变更前请核验业务峰值、备份保留要求与合同报价。

## 运行

在仓库根目录使用 Python 3.10+，仅依赖标准库。将下方示例保存为 input.json 即可使用文件输入。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path>` 必选其一，`--input -` 从标准输入读取。JSON 使用 UTF-8，可带 BOM。
`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
有效输入默认返回 0。加 `--strict-exit` 后有 CRITICAL 返回 2（含演示），仅 INFO 或 WARNING 返回 0。无效输入、参数或文件返回 1，错误写入标准错误。

## 输入示例

```json
{
  "thresholds": {"stale_days": 90},
  "instances": [
    {"cloud":"A","id":"gpu-a","monthly":"280.25","cpu_p95":12,"mem_p95":20,"net_p95":8,"gpu_p95":10,"target_monthly":200},
    {"cloud":"B","id":"vm-b","monthly":400,"cpu_p95":42,"mem_p95":35,"net_p95":6,
     "commitment":{"term_months":12,"upfront":400,"monthly":300}}
  ],
  "assets": [
    {"cloud":"A","id":"snap-a","monthly":5,"kind":"snapshot","age_days":91}
  ]
}
```

示例的降配月省 80.25 元，年省 963.00 元。快照待复核月费 5.00 元。原规格预留方案第 4 个月回本，期内净节省 800.00 元。严格模式返回 0。

## 输入字段

根对象只接受可选的 `instances`、`assets`、`thresholds`。前两项各为至多 10000 条的数组，缺省为空，合计至少一项。各层均拒绝重复键、未知字段和 null。

数值允许 JSON 数或十进制字符串，整数部分 1 至 15 位 ASCII 数字，不接受指数、布尔值、空格、加号、非有限值或负数。负零归零。金额统一人民币元，最多两位小数。百分数取 0 至 100，最多六位小数。整数不写小数点。

|对象|字段与约束|
|---|---|
|两种资源共有，必填|cloud 云标识、id 全局唯一资源标识，均为区分大小写的脱敏字符串，匹配 `[A-Za-z][A-Za-z0-9_-]{0,63}`。monthly 为当前月费，实例使用按需价|
|instances 每项必填|cpu_p95、mem_p95、net_p95 为同一观测窗口的 CPU、内存、网络带宽利用率 P95 百分数|
|instances 每项可选|gpu_p95 为 GPU 利用率百分数，省略表示无 GPU，GPU 实例应提供。target_monthly 为严格低于当前月费的降配月报价。commitment 为同一原规格的独立承诺报价对象|
|commitment 全部必填|term_months 正整数月，upfront 一次性预付额，monthly 为预付之外的每月费用|
|assets 每项必填|kind 为 disk 时另需 attached 布尔值，eip 时另需 associated 布尔值，snapshot 时另需 age_days 非负整数天。三类字段互斥|
|thresholds 可选对象|下表四个参数均可单独覆盖。要求 0 < idle_pct < down_pct < saturation_pct ≤ 100，stale_days 为正整数|

## 判定顺序和边界

全部默认及自定义阈值均为**拟议 / PENDING_POLICY_PARAM**。实例按下表从上至下首次命中即停止，无 GPU 时忽略该指标。

|参数及默认值|条件|status / level|
|---|---|---|
|saturation_pct 80%|CPU、内存、GPU 任一严格大于阈值，等于时继续判断|SATURATED / WARNING|
|idle_pct 5%|CPU、GPU、网络全部严格低于阈值，等于时继续判断|IDLE / CRITICAL|
|down_pct 30%|CPU、内存、GPU、网络全部严格低于阈值，等于时不降配|OVERPROVISIONED / WARNING|
|其余实例|以上均未命中|RIGHT_SIZED / INFO|
|磁盘、公网 IP|attached 或对应的 associated 为 false|ORPHAN_DISK 或 UNASSOCIATED_EIP / WARNING|
|stale_days 90 天|快照 age_days 严格大于阈值，等于时保留|STALE_SNAPSHOT / WARNING|
|其余资产|未命中资产风险|OK / INFO|

## JSON 输出与口径

- 根对象含 policy（拟议标记）、disclaimer（辅助测算声明）、thresholds（四项生效值）、resources（实例在前、资产在后，各自保持输入顺序）、totals（汇总）。数值均为定点字符串，金额按 ROUND_HALF_UP 保留两位。
- resources 每项含 cloud、id、kind（实例为 instance，其他沿用输入）、monthly、status、level、monthly_savings、annual_savings、commitment。仅已给出降配报价的 OVERPROVISIONED 计算月省 monthly − target_monthly，年省为月省乘 12，其余两项节省均为 null。
- commitment 未报价时为 null。已报价时含 term_months、upfront、monthly 三项报价及 monthly_difference（原月费减承诺月费）、term_savings（月差额乘期限减预付额）、breakeven_months、profitable（期内净节省严格为正的布尔值）。若 profitable 为 false，INFO 升为 WARNING，原有风险级别保留。
- 月差额为正时，breakeven_months 为预付额除以月差额后向上取整的月数，零预付为 0。若超过期限，仅表示按相同价格延续时的理论回本月。月差额非正时返回 null。
- totals 含 monthly_spend（全部月费）、idle_monthly（闲置实例月费）、cleanup_monthly（三类异常资产月费）、monthly_savings 和 annual_savings（仅合计上述降配节省）。闲置与清理金额表示待复核支出，预留比价与降配互不叠加。
- Markdown 展示生效阈值、费用概览、资源明细及独立预留方案，缺失的降配估算显示为“—”。

仅处理已汇总的结构化数据，不解析日志或自行计算 P95。假定各月用量与报价稳定、各资源费用无重复。未计迁移成本、资金时间价值、跨资源抵扣和税差。内存仅参与饱和与降配判断，闲置标签不代表可安全停机。工具不执行云资源变更。
