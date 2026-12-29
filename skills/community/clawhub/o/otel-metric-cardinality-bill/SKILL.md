---
name: otel-metric-cardinality-bill
display_name: "OpenTelemetry 指标高基数（Cardinality）爆炸、Trace 采样率与可观测性账单激增审计器"
version: "1.0.0"
description: "Estimate active series, monthly log and trace charges, and incremental remediation savings offline."
description_zh: "上线前检查无界标签和序列上限，比较头尾采样账单，测算逐步整改的月度节省。"
---
# 使用示例

Python 3.10+，只用标准库。在技能目录运行。所有阈值、费率与采样策略均为**拟议 / PENDING_POLICY_PARAM**。
仅作预算辅助工具，非最终审计结论或实际账单。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format json|md` 默认 json。
有效输入默认退出 0。加 `--strict-exit` 后存在 CRITICAL 退出 2，无风险或仅 WARN 退出 0。
演示严格模式退出 2。输入或参数错误退出 1，诊断写入标准错误。

将下列 UTF-8 JSON 保存为 input.json。示例月费为 192 USD，触发 WARN，严格模式退出 0。
删标签节省 30，合并桶再省 2，改用尾采样节省 54，整改后月费 106 USD。

```json
{
  "days": 30,
  "compute_usd": 1000,
  "policy": {
    "metric_cap": 36, "cluster_cap": 36, "included_series": 0,
    "usd_per_series": 1, "warn_pct": 10, "critical_pct": 20
  },
  "metrics": [
    {"id": "duration", "labels": {"method": 3, "zone": 2}, "buckets": 4, "target_buckets": 2}
  ],
  "logs": [
    {"retention_days": 7, "daily_gb": 2, "usd_per_gb": "0.1"}
  ],
  "traces": {
    "mode": "head", "daily_gb": 10, "usd_per_gb": 1,
    "error_pct": 15, "head_pct": 50, "tail_error_pct": 100, "tail_ok_pct": 20
  }
}
```

## 输入约定

除注明可选外均必填，拒绝重复键、多余字段。数值可用普通十进制 JSON 数字或字符串，
整数部分 1 至 16 位，小数部分最多 12 位，范围 0 至 10^15，允许负零并归零。
整数允许零小数部分。拒绝布尔和非有限值。数字和数值字符串均拒绝科学计数法。
字符串值与键名不允许空白或控制字符（含 C0、DEL、C1）。JSON 结构间可使用标准空白。
标识符区分大小写，须完整匹配 `[A-Za-z_][A-Za-z0-9_.:-]{0,127}`。

|字段|含义与约束|
|---|---|
|days / compute_usd|账期天数整数 1 至 31，同期计算费用 USD 必须大于零|
|policy.metric_cap / cluster_cap|单指标、全局序列上限，独立正整数|
|policy.included_series / usd_per_series|全局免费条数为整数，超额每条每月 USD 单价|
|policy.warn_pct / critical_pct|费用占比百分数，前者严格小于后者，可超过 100|
|metrics|0 至 1000 项，每项 id 为唯一标识符，labels 为最多 32 个标签标识符到正整数去重值数的映射|
|metrics[].buckets / target_buckets|可选，经典直方图当前桶数（含末桶），目标桶数默认同当前，均正整数，目标不得更大或单独出现。提供桶数时禁止另列 le|
|logs|0 至 1000 个独立流量档，每档 retention_days 为唯一正整数，daily_gb 为日摄入 GB，usd_per_gb 为含该留存期的每 GB 价格|
|traces.mode / daily_gb / usd_per_gb|当前策略 head 或 tail，采样前日 GB，采样后每 GB 单价|
|traces.error_pct / head_pct / tail_error_pct / tail_ok_pct|错误字节占比、头采样率、错误和正常尾采样率，均为 0 至 100 的百分数，错误保留率不低于正常保留率|

## 规则与边界

|条件|结果|
|---|---|
|标签全名忽略大小写命中 user_id、request_id、trace_id、email、url_path|无论去重数，UNBOUNDED_LABEL 严重。url_path 约定为原始路径，模板路径请用 route 等不同名称|
|单指标或集群序列数大于对应上限|METRIC_CAP 或 CLUSTER_CAP 严重，等于或小于不报|
|当前月费占计算费用百分比 ≤ warn_pct|无费用告警|
|warn_pct < 占比 ≤ critical_pct|SPEND_RATIO 为 WARN|
|占比 > critical_pct|SPEND_RATIO 为 CRITICAL|

- 活跃序列为所有标签去重数的乘积，空映射按 1。经典直方图再乘（桶数 + 2），包含 sum 和 count。
  按全部组合同时活跃估算，相关标签可能导致高估。月指标费为 max(总条数 − 免费条数, 0) × 单价。
- 仅省略 `target_buckets` 时沿用已校验的 `buckets`，与显式填写相同桶数的报告和退出码一致。
  显式填写 `null` 或 0 均无效。例如，将上例的 `metrics` 替换为
  `[{"id":"duration","labels":{},"buckets":10}]` 后，活跃序列为 12 条，合并桶节省 0 USD，
  当前月费为 168 USD，仅触发 WARN，严格模式退出 0。
- 每档日志 GB 为日量乘天数，留存已包含在档位报价中。尾采样有效百分数为
  (error_pct × tail_error_pct + (100 − error_pct) × tail_ok_pct) / 100。
  两方案独立应用于原始月 GB，按期望字节数计价。月费为指标、日志、采样后链路费用之和。
  仅当前方案按未舍入金额交叉相乘判级。未计采集器开销、税、压缩和其他折扣。
- 每步选当前可减少序列最多的指标与标签对，平局按 id、标签名升序，最多五步，跳过基数 1。
  然后合并桶，再切到 tail。各步按前后账单差计节省，负数表示增支，已用 tail 则采样节省为零。
  方案未评估标签丢失对查询和告警的影响，需人工复核。

## JSON 输出

所有数值输出为无指数十进制字符串，去掉无意义尾零。Decimal 精度 640，只有展示用 spend_pct
按 ROUND_HALF_UP 舍入到小数点后六位。Markdown 展示对应摘要。

|字段|内容|
|---|---|
|title / policy_status / disclaimer|标题、拟议标记、辅助工具声明|
|days / compute_usd / policy / mode|账期、计算费用、全部同名策略字段、当前采样方式|
|metrics[]|id、series 活跃条数、risky_labels 风险标签名数组|
|active_series / overage_series / metric_usd|总条数、超额条数、指标月费|
|logs[]|retention_days、gb 月量、usd_per_gb、usd 月费|
|log_gb / log_usd / raw_trace_gb|日志月量、日志月费、采样前链路月量|
|plans.head / plans.tail|各含 sample_pct 有效率、trace_gb 月量、trace_usd 链路费、total_usd 总月费、spend_pct 占比|
|savings.drops[]|id、label、removed_series 当步减少条数、saved_usd 当步节省|
|savings|除 drops 外含 after_drop_series 删标签后条数、final_series 合桶后条数、labels_usd、buckets_usd、tail_usd 三步节省、optimized_usd 新月费、saved_usd 总节省|
|alerts[]|level（WARN 或 CRITICAL）、code 规则码、detail 中文说明，无风险为空数组|

## 资源索引

- `engine.py` 离线 CLI 与内置演示
- `test_engine.py` 边界、账单及命令行回归测试
- `SKILL.md` 输入示例及计价约定
