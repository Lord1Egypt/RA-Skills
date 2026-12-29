---
name: api-ratelimit-burst-sim
display_name: "API 限流算法（令牌桶/漏桶/滑动窗口）突发承载、边界双倍穿透与多租户公平性仿真器"
version: "1.0.0"
description: "Replay shared API limits and audit window leakage, burst budgets and Jain fairness."
description_zh: "对同一请求序列比较四种全局限流算法，排查跨窗突发、下游容量风险和租户争用。"
---
# API 限流仿真

适用于上线前参数评审、压测序列回放和 429 分布排查。仅为辅助仿真工具，非最终审计结论，不能替代实际压测。
所有配置及告警阈值均为拟议 / PENDING_POLICY_PARAM，无隐含业务默认值。

## 使用示例

从仓库根目录运行，Python 3.10+，仅用标准库。

~~~sh
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
~~~

`--demo` 与 `--input <path>` 必选其一，`--format json|md` 默认 md，`-h/--help` 显示帮助。
有效输入默认退出 0。加 `--strict-exit` 后任一 CRITICAL 返回 2，仅 WARN 或无告警返回 0。参数或输入错误写 stderr 并返回 1。
演示为合成数据，固定窗口峰值 4，触发三类告警。下列 case.json 仅触发 WARN，固定窗口放行 3，其他算法各放行 2。

```json
{
  "window_s": 1, "limit": 2, "rate_qps": 2, "burst": 2,
  "safe_qps": 4, "fairness_min": "0.8",
  "requests": [
    {"id":"r1","tenant":"A","time_s":"0.99"},
    {"id":"r2","tenant":"B","time_s":"0.99"},
    {"id":"r3","tenant":"A","time_s":1}
  ]
}
```

## JSON 输入

UTF-8 对象，支持 BOM。字段全部必填，拒绝多余键、重复键、布尔数值及非有限数。
数值可用 JSON 数字或普通十进制字符串（整数部分 1 至 13 位，可带负号，小数部分若有须为 1 至 9 位）。
按解析后精度最多 9 位小数，上限 10^12，负零归零。标识请仅使用脱敏代号。

|字段|约束及单位|
|---|---|
|window_s / limit|正秒数 W / 正整数单窗限额 L|
|rate_qps / burst|正数每秒补充或排水量 R / 正整数桶容量 B|
|safe_qps|下游安全 QPS，正数|
|fairness_min|Jain 下限，(0,1]|
|requests|1 至 100000 个请求对象，按到达时间非递减，同刻按数组顺序|
|requests[].id / tenant|请求唯一标识 / 可重复租户标识，均匹配 `[A-Za-z0-9_-]{1,48}`，区分大小写|
|requests[].time_s|非负到达秒数 t，以 0 为窗口原点|

## 规则与边界

各算法独立使用同一序列，全部租户共享状态。每次请求成本为 1，拒绝计 HTTP 429，不占用配额。

|判定|结果|
|---|---|
|fixed 固定窗口|在 [kW,(k+1)W) 内最多放行 L，右端点重置|
|sliding 滑动日志|移除时间 ≤ t−W 的放行记录，剩余少于 L 才放行|
|token 令牌桶|初始满桶，每次先补 R×时间差，上限 B，余额 ≥ 1 扣 1 放行|
|leaky 漏桶|初始空桶，连续排水至最低 0，水位加 1 ≤ B 才接纳并加 1|
|BOUNDARY → fixed|固定窗口实际放行在 (t−W,t] 的最大计数 P ≤ L 无警，L < P < 2L 为 WARN，P = 2L 为 CRITICAL|
|DOWNSTREAM → token|满桶加一秒补充预算 B + R > safe_qps 为 CRITICAL，等于或低于安全值无警|
|FAIRNESS → 对应算法|按全部有请求的租户放行数 x（包括零）算 J = (Σx)² / (n × Σx²)，严格低于 fairness_min 为 CRITICAL|

首个请求必放行，J 分母非零。比较用精确交叉乘积。放行数分布受需求差异影响，低分需结合限流率排查，无法单独证明因果。
漏桶统计入队，水位与令牌余额互补，因此两桶接纳结果相同。未模拟出队延迟、分布式同步或重试。
下游仅校验令牌桶一秒保守配置预算，不预测实际峰值，也不校验窗口策略的下游容量。工具不生成代理配置。

## JSON 输出

- `policy`、`disclaimer` 为政策标签和免责声明字符串。整数计数以 JSON 整数输出，其余数值用定点字符串。比值按 ROUND_HALF_UP 保留八位，零统一为 "0"。
- `parameters` 含输入的六个同名数值参数，`request_count` 为总请求数，`burst_plus_rate_qps` 为 B + R。
- `fixed_peak` 包含 `count`（P）、`end_s`（首次达到峰值的到达秒数）、`multiple`（P/L）、`excess`（超限次数，最低 0）。
- `algorithms` 以 fixed、sliding、token、leaky 为键。各对象有 `allowed`、`rejected_429`、`jain`、`jain_exact`（未约分的分子/分母字符串）、`tenants`。
- `tenants` 以租户标识为键，各值含 `allowed`、`rejected_429` 和 `throttle_rate`（该租户拒绝数除以请求数）。
- `alerts` 为数组，无警为空。各项含 `level`（WARN 或 CRITICAL）、`code`（见边界表）、`target`（算法键）、`message`（中文说明）。

## 资源索引

- `engine.py` 提供 CLI、演示和报告。
- `test_engine.py` 提供边界、输入和进程测试。
