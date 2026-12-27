---
name: ai-model-gateway-sla-audit
display_name: 企业大模型多模型网关并发压测、TTFT/SLA 达标与降级成本核验器
version: "1.0.0"
description: Audit offline LLM gateway load-test summaries against latency, throughput, saturation, failover and token budget limits.
description_zh: 用于多模型网关压测验收前的并发、首字时延、资源峰值、熔断与降级成本核验。
examples_zh:
  - 检查压测窗口的 P99 首字时延和 GPU 峰值是否超限
  - 按主备路由输入输出用量核对每百万 Token 预算
---

# 企业大模型多模型网关并发压测、TTFT/SLA 达标与降级成本核验器

仅供辅助筛查，不构成最终审计或验收结论。所有默认和覆盖阈值均为**拟议 / PENDING_POLICY_PARAM**。先确认统计窗口、失败分类、计费口径和合同阈值，再用脱敏汇总数据运行。缺项请补采，勿用演示值代填。

## 使用

在技能目录用 Python 3.10+ 运行，无需安装依赖。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，路径为 `-` 时读标准输入。可选 `--format json|md` 默认 md，`-h/--help` 查看帮助。有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 返回 2，无告警或仅 WARNING 返回 0。参数或输入无效返回 1，错误写入 stderr。演示含超限，首条命令返回 2。

## 输入示例 sample.json

```json
{
  "metrics": {
    "concurrency": 100, "requests": 10000, "duration_s": 100,
    "errors": 6, "timeouts": 4, "tp": 98, "tn": 100, "fp": 1, "fn": 1,
    "ttft_p50_ms": 350, "ttft_p95_ms": 900, "ttft_p99_ms": 1500,
    "e2e_p50_ms": 1500, "e2e_p95_ms": 3200, "e2e_p99_ms": 5000,
    "batch_s": 90, "gpu_pct": 80, "cpu_pct": 70, "memory_pct": 75,
    "fallback_ms": 800
  },
  "routes": [
    {"id":"A","role":"primary","input_tokens":600000,"output_tokens":300000,"input_price":4,"output_price":12},
    {"id":"B","role":"fallback","input_tokens":60000,"output_tokens":40000,"input_price":20,"output_price":80}
  ],
  "policy": {"cost_per_1m":"10.4"}
}
```

示例应退出 0。成功 9990 次，可用率 99.9%，主备费用分别为 6 元和 4.4 元，合计一百万 Token，综合单价恰好达标。

## 字段和统计口径

UTF-8 JSON 对象，可带 BOM。除 policy 外示例字段均必填。拒绝多余键、重复键、布尔数值和非有限数。数值用 JSON 数或普通十进制字符串（可有负号，整数部分 1 至 19 位，无空格或指数），范围 0 至 10^18，最多九位小数。百分数按 0 至 100 填写，负零归零。计数、Token 数和并发数含并发目标须为整数。

- metrics 为一个窗口的对象。下表到 fallback_ms 为直接实测字段。并发取峰值，首字与端到端分位数取同一成功请求集，降级取最大切换时延。batch_s 为指定批次耗时。
- duration_s 为正窗口秒数，requests 为正请求总数。errors 仅计非超时错误，timeouts 单计超时。成功量 S = requests − errors − timeouts。可用率按请求计算。
- tp、tn、fp、fn 为独立熔断测试中正确触发、正确不触发、误触发、漏触发次数，合计 N 须为正。缺少应触发或不应触发样本报 WARNING，代码 breaker_coverage。
- routes 为 2 至 1000 个计费行，id 区分大小写且唯一，以英文字母开头，限 ASCII 字母、数字、下划线和连字符，共 1 至 32 位。role 仅 primary、fallback，两类均须出现。input_tokens、output_tokens 合计须为正，input_price、output_price 均为元/百万 Token。各行加权额为输入量乘输入价加输出量乘输出价，除以一百万得费用。计入所有列出的计费用量，包括已计费重试。
- policy 为可选对象，可用表中任意指标名覆盖对应阈值。并发目标、错误率与超时率上限须为正。每项独立比较。

## 拟议边界

|指标|达标条件|单位或算法|
|---|---|---|
|concurrency|≥100|并发数|
|ttft_p50_ms / ttft_p95_ms / ttft_p99_ms|≤500 / 1000 / 1500|毫秒|
|e2e_p50_ms / e2e_p95_ms / e2e_p99_ms|≤2000 / 4000 / 6000|毫秒|
|batch_s|≤300|秒|
|gpu_pct / cpu_pct / memory_pct|各 ≤80|峰值 %|
|fallback_ms|≤800|毫秒|
|tps|≥1000|总输出 Token / duration_s|
|rpm / rps|≥600 / 10|60 × S / duration_s 和 S / duration_s|
|error_pct / timeout_pct|各 <1|各自次数 × 100 / requests|
|availability_pct|≥99.9|S × 100 / requests|
|breaker_pct|≥99|(tp + tn) × 100 / N|
|cost_per_1m|≤10|总加权额 / 总 Token|

任一未达标报 CRITICAL，代码为指标名。实测 P50、P95、P99 未依次非递减报 ttft_conflict 或 e2e_conflict，首字超过同分位端到端报 p50_conflict、p95_conflict 或 p99_conflict，并发超过请求量报 concurrency_conflict。S 为负报 requests_conflict 并省略 rpm、rps、error_pct、timeout_pct、availability_pct。上述冲突均为 CRITICAL。

## 输出与局限

JSON 顶层对象包含以下字段。所有数值以普通十进制字符串输出，去除无意义尾零。Markdown 展示核验提示、指标表与费用表。

- policy 为拟议标记，disclaimer 为辅助筛查声明。
- checks 数组每项含 metric 指标名、label 中文标签、actual 实测值、op 合格方向、limit 生效阈值、passed 布尔结果、numerator 分子、denominator 分母。直接值分母为 1。actual 按 ROUND_HALF_UP 最多显示九位小数，判定用未舍入交叉乘积。
- routes 数组每项含 id、role、tokens 合计量、yuan 费用。total_tokens 和 total_yuan 为窗口总量与总费用。
- alerts 数组每项含 level（WARNING 或 CRITICAL）、code、message，无告警为空数组。

工具离线复核汇总值，不发起压测，不重算原始分位数，不验证路由日志真实性、计费折扣或时间可用率。不同窗口请分开核验。
