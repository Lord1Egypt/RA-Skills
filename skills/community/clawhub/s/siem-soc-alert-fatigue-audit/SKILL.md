---
name: siem-soc-alert-fatigue-audit
display_name: "SIEM / SOC 安全告警疲劳度、误报率、MTTD/MTTR SLA 与去重规则效能审计器"
version: "1.0.0"
description: "Audit per-rule noise, shift workload, SLA breaches and incident compression offline."
description_zh: "按检测规则、班次和严重级别复核告警质量、响应时效、洪泛循环与潜在节省工时。"
---
# SIEM / SOC 告警运营审计

适用于规则调优、交接班复盘和 SLA 抽查。仅作辅助工具，不构成最终审计结论。
全部默认值和自定义阈值均为**拟议 / PENDING_POLICY_PARAM**，须结合实际约定复核。
离线运行，仅需 Python 3.10+ 标准库。演示均为合成数据。

## 使用示例

在技能目录执行。将下方 JSON 保存为 UTF-8 的 case.json 即可复现。

~~~text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
~~~

必选且互斥的来源为 `--demo` 和 `--input PATH`，PATH 为 `-` 时读取标准输入。
`--format json|md` 默认 md，`-h/--help` 显示帮助。输入或命令错误返回 1。
正常生成报告返回 0，启用 `--strict-exit` 且有 CRITICAL 时返回 2。仅 WARNING 仍返回 0。

~~~json
{
  "as_of": "2026-01-01T10:00:00Z",
  "shifts": [
    {"id":"Day","start":"2026-01-01T08:00:00Z","end":"2026-01-01T16:00:00Z","analysts":2}
  ],
  "alerts": [
    {
      "id":"A1","rule":"Baseline","incident":"CaseA","shift":"Day",
      "severity":"Critical","verdict":"TP","raw_events":12,
      "occurred":"2026-01-01T08:00:00Z","detected":"2026-01-01T08:02:00Z",
      "ack":"2026-01-01T08:12:00Z","resolved":"2026-01-01T09:02:00Z"
    }
  ],
  "policy":{"cap":50,"sla":{"Critical":{"MTTA":10,"MTTR":60}}}
}
~~~

此例人均 0.5 条，压缩比 12:1，确认和解决均恰好达到目标，findings 为空，退出 0。

## JSON 输入

根对象必含 as_of（审计截止时刻）、shifts 和 alerts（非空数组），可选 policy。
字段名区分大小写，拒绝重复键和额外字段。时间统一为 UTC 整秒 YYYY-MM-DDTHH:MM:SSZ。
标识符为 ASCII 字母开头，后接 ASCII 字母、数字、下划线或短横线，总长 1–48。仅输入脱敏代号。
字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000–001F、U+007F–009F），包括转义写法。
数值接受普通十进制 JSON 数或字符串，整数部分 1–9 位，小数最多 6 位，非负，禁用指数和布尔值。

- shifts 每项必填唯一 id、start、end、analysts（正整数）。每个实际班次独立编号，
  start ≤ as_of，时长大于零且至多 24 小时。允许并行团队和跨日班次，按开始日归属。
- alerts 每项必填唯一 id、rule（规则）、incident（事件单，可重复）、shift（班次 id）、
  severity（Critical/High/Medium/Low）、verdict（TP 真阳性、FP 误报、BTP 良性真阳性、
  UNTRIAGED 未分诊四选一）、raw_events（本条独占原始事件数，正整数）及以下四个时刻。
- occurred 发生 ≤ detected 检出 ≤ ack 确认 ≤ resolved 解决或约定遏制完成 ≤ as_of。
  detected 落在所指班次 [start,end)。ack 和 resolved 未完成时填 null；
  未确认必须未分诊且未解决，已确认可仍未分诊，已解决必须已有分类。
- policy 可部分覆盖下表参数以及 sla。sla 按级别嵌套，可逐项覆盖 MTTD、MTTA、
  MTTR 的非负分钟目标，MTTR ≥ MTTA。未提供的字段沿用默认值。

|级别|MTTD|MTTA|MTTR|
|---|---:|---:|---:|
|Critical|5|10|60|
|High|15|30|240|
|Medium|60|120|480|
|Low|240|480|1440|

## 规则与边界

|参数与默认值（拟议）|判断与处置|
|---|---|
|cap 50，正数|每班告警数 / analysts > cap 为 SATURATION，CRITICAL|
|fp_pct 80，0–100|FP 占本规则全部告警百分比 > 阈值为 HIGH_FP|
|volume_pct 20，0–100|规则条数高于各规则平均值且占全部告警百分比 > 阈值为 HIGH_VOLUME|
|window_minutes 5，正数；flood_count 5，整数 ≥ 2|同规则同事件单按检出时间滑窗，含两端，峰值 ≥ 条数线为 FLOOD，取最早峰值|
|minutes_per_fp 6，非负|假设消除前十规则全部 FP，工时 = 对应 FP 总条数 × 单条分钟 / 60|
|sla 见上表|单条耗时 > 对应目标触发 MTTD_OVER、MTTA_OVER 或 MTTR_OVER，Critical 的后两项为 CRITICAL|

其余提示均为 WARNING。严格大于时等于目标不触发。按原始值判断，Decimal 计算，
派生百分比、比值、统计分钟及工时按 ROUND_HALF_UP 保留六位小数，零统一为 0。
MTTD 自发生至检出，MTTA 和 MTTR 均自检出起算。未完成项计至 as_of 判断超时，
仅已完成样本参与对应指标均值和分位数。升序零基位置 (n−1) × 分位比例，线性插值。
每条告警独立计时。各分类分母均含未分诊。Top-10 仅取有 FP 的规则，按 FP 数降序、
规则标识升序，贡献率分母为全量 FP。无 FP 时排行为空，工时为零。

## JSON 输出

所有数值为普通十进制字符串，空样本的统计量为 null。根字段如下。

- title、disclaimer、policy_tag、policy、as_of 分别为标题、辅助声明、拟议标签、
  补全默认值后的输入策略、审计截止时刻。
- summary 含 raw_events、alerts、incidents（唯一事件单数）、compression（原始数 / 单数）、
  reduction_pct（原始数减单数后占原始数百分比）、reclaimable_hours（预计可回收小时）。
- shifts 数组每项含 id、start、end、analysts、alerts、per_analyst。
- rules 数组每项含 rule、alerts、counts、rates_pct、volume_pct。counts 和 rates_pct
  均按 TP、FP、BTP、UNTRIAGED 分列条数与百分比。
- top10 数组每项含 rule、fp、share_pct、cumulative_pct、hours。
- sla 按级别再按 MTTD、MTTA、MTTR 分组，每项含 target、completed、pending、
  breaches（含在途超时）、p50、p90、mean。
- floods 数组每项含 rule、incident、peak、start、end（峰值窗口首末检出时刻）。
- findings 数组每项含 level、code、subject（班次、规则、告警 id 或 规则/事件单）。

## Markdown 输出

风险提示中的 subject 和各表中的班次、规则、事件单标识符均用行内代码显示，保留下划线等原文。
洪泛提示的 `规则/事件单` 整体显示为一段行内代码。JSON 中的标识符保持原值。

## 局限与资源索引

班次均值无法反映个人负荷分布，在岗班次仅计截止时已检出的量。需上游保证事件互斥、
事件单归并准确、解决口径一致。压缩比反映总体归并效果，不能单独证明抑制策略的因果效果。
洪泛与高量仅提示复核，估算不保证实际收益。不检查日志留存期限。

- engine.py 提供 CLI、计算和中文报告。
- test_engine.py 使用标准库在同一进程内验证计算、CLI 输出和退出码。
