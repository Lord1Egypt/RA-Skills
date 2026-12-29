---
name: microservice-retry-cascade
display_name: "微服务调用链熔断阈值、级联重试放大风暴（Retry Storm）与超时预算树审计器"
version: "1.0.0"
description: "Audit synchronous service graphs for retry amplification, timeouts, cycles, circuit breakers and bulkheads."
description_zh: "上线前检查网关到下游的同步调用路径、重试放大、超时缺口、熔断和并发隔离配置。"
---
# 微服务同步调用链审计

仅为静态分析辅助工具，不构成最终审计结论或实测性能证明。默认及自定义策略阈值均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方脱敏示例另存为 input.json 后可执行后两条命令。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format md
```

`--demo` 与 `--input 路径` 必选其一，`--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。
有效输入默认退出 0。加 `--strict-exit` 后有 CRITICAL 返回 2，无告警或仅 WARNING 返回 0。参数或输入错误返回 1，错误写入 stderr。
演示含三跳 64 倍放大、单跳缺口、熔断与隔离缺失及正常缓存分支，关键路径预算为 1128 ms，严格模式退出 2。

```json
{
  "gateway": "edge",
  "sla_ms": "22.5",
  "retry_cap": 2,
  "services": [
    {"id": "edge", "timeout_ms": "22.5"},
    {"id": "catalog", "timeout_ms": 10}
  ],
  "calls": [
    {
      "caller": "edge", "callee": "catalog", "critical": true,
      "retries": 1, "backoff_ms": [1.5], "overhead_ms": 1,
      "breaker": {"error_rate_pct": 50, "min_volume": 20, "half_open_probes": 2},
      "bulkhead_limit": 8
    }
  ]
}
```

示例所需预算为 10 × 2 + 1.5 + 1 = 22.5 ms，放大 2 倍，恰好满足边界，退出 0。

## JSON 输入

UTF-8（允许 BOM），拒绝重复键、未知字段和 null。除标明可选外均必填。
数值用 JSON 数字或同格式字符串，非负定点十进制，整数部分为 1–9 位 ASCII 数字，无多余前导零，若有小数点则其后为 1–6 位数字。
两种形式均拒绝指数、非有限值及布尔值代替数值。数值字符串不允许空白或前导加号。负零归零，整数按数值判断，最大为 999999999，另有上限的字段见下表。
时间单位均为 ms。`sla_ms` 和 `timeout_ms` 的范围为 [0.000001, 999999999.999999]，`backoff_ms` 每一项和 `overhead_ms` 的范围为 [0, 999999999.999999]。这些位数限制仅适用于输入，计算结果可超过该上限。
所有 ID 均须完整匹配下表格式，禁止 C0、DEL 和 C1 控制字符（包括 JSON 转义解码后的字符）。

|对象|字段与约束|
|---|---|
|顶层|gateway 为已定义入口 ID，sla_ms 为正数，retry_cap 可选正整数，默认 32 倍|
|services 数组（1–64 项）|id 唯一，匹配 `[A-Za-z][A-Za-z0-9_-]{0,47}`，区分大小写。timeout_ms 可选正数，为该服务每次调用的总超时|
|calls 数组（0–512 项）|caller、callee 引用服务 ID，有向对唯一。critical 为布尔值，表示该依赖是否关键|
|每条调用的预算|retries 为 0–999 的整数，backoff_ms 为等长非负数数组，每次重试前一项，overhead_ms 为单轮全部尝试的总额外开销，非负|
|每条调用的保护|可选 bulkhead_limit 为并发上限正整数。可选 breaker 对象允许缺项以审计缺失|
|breaker|error_rate_pct 为 (0,100] 的百分数，min_volume 为最小请求量正整数，half_open_probes 为半开探测次数正整数|

## 规则与边界

|检查|通过或边界|触发|
|---|---|---|
|RETRY_STORM|每条入口至叶路径连乘各边 (1 + retries) ≤ retry_cap|大于上限为 CRITICAL|
|TIMEOUT_CASCADE|上游超时 ≥ 下游超时 × (1 + retries) + 退避总和 + overhead_ms|小于所需为 CRITICAL|
|SLA_EXCEEDED|入口超时及所有已知路径预算 ≤ sla_ms|任一超过为 CRITICAL|
|MISSING_TIMEOUT|服务已配置超时|缺失为 CRITICAL|
|INCOMPLETE_BREAKER|熔断三项齐全|任一缺失，关键依赖为 CRITICAL，其余为 WARNING|
|MISSING_BULKHEAD|配置并发隔离上限|缺失为 WARNING|
|SYNC_CYCLE / UNREACHABLE|无同步环且全部可达|环路含自环为 CRITICAL，入口不可达为 WARNING|

从叶超时向上回推，每层取本层配置超时与按单跳公式代入下层回推预算所得值的较大者。
各分支按最长路径处理，保留配置余量，不重复相加嵌套超时。孤立入口为 1 倍。
全图检查调用边和环路，路径仅从入口枚举，共享下游分别计入。入口可达环路时 paths 为空。
超过 4096 条路径按输入错误处理。十进制精度 224 位，ROUND_HALF_UP，范围内加乘精确。

## JSON 输出

所有计算数值为去尾零的定点字符串。顶层字段如下。

- policy、disclaimer 为策略标记和免责声明，gateway、sla_ms、retry_cap 为入口和生效参数。
- critical_path_ms 为最大路径预算，任一路径预算未知或无路径时为 null。
- edges 数组逐边含 caller、callee、attempts（含首次）、backoff_sum_ms、overhead_ms、caller_ms、callee_ms、required_ms（单跳所需）。未配置的超时及无法计算的所需值为 null。
- paths 数组逐路径含 nodes（有序 ID 数组）、multiplier、budget_ms（沿途缺少超时为 null）。
- alerts 数组逐项含 level（CRITICAL 或 WARNING）、code（见表）、message（中文说明），无告警为空数组。

Markdown 报告列出策略标记、免责声明、入口与预算摘要、风险提示、单跳预算和入口至叶路径。未知值显示为“未知”，入口可达环路时提示暂停路径测算。
入口摘要、告警正文和两张表中的服务 ID 均以行内代码显示，保留下划线，便于区分 `svc-_blue_` 与 `svc-blue`。告警正文中的熔断字段名和 `SLA` 也以行内代码显示。JSON 中的 ID 和告警消息保留原文。

仅模拟同步最坏重试，不合计串行兄弟调用或共享节点流量，不预测实际失败率、取消传播、隔离容量或熔断器是否生效。外部依赖也须建模为服务。仅输入脱敏 ID。

## 资源索引

- `engine.py` — 标准库 CLI 与内置示例
- `test_engine.py` — 边界、图遍历及命令行回归测试
