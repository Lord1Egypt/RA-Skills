---
name: grpc-fanout-tail
display_name: "并行调用序列化开销与尾延迟"
version: "1.0.0"
description: "Estimate fan-out maximum P99 from independent empirical distributions and compare synchronized traces offline."
description_zh: "离线估算每次调用编解码开销和并行最大延迟 P99，对照同步样本。"
---
# 并行调用序列化开销与尾延迟

用于服务请求设计、载荷调整和并行等待预算复核。仅作离线设计辅助工具，须经专业复核，不构成最终审计结论。
独立性假设、线性开销模型、告警规则和上限均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+。输入来源二选一，默认输出 json，可用 -h 或 --help 查看帮助。

~~~bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input request.json --format json --strict-exit
~~~

以下为 request.json 的模拟数据。两路开销分别为 0.1 和 0.2 ms。
在 10.2 ms 处联合累计概率为 0.988036，在 28.1 ms 处达到 0.994。
模型 P99 为 28.1 ms，同步 P99 为 35 ms，差值为 6.9 ms。
触发 TRACE_HIGHER 和 TRACE_LIMIT，严格模式返回 2。内置演示使用相同数据。

~~~json
{
  "independent": true,
  "p99_limit_ms": "30",
  "calls": [
    {"id": "lookup", "payload_bytes": 4000, "encode_ns_per_byte": 15,
     "decode_ns_per_byte": 10, "histogram": [[8, 994], [28, 6]]},
    {"id": "detail", "payload_bytes": 8000, "encode_ns_per_byte": 20,
     "decode_ns_per_byte": 5, "histogram": [[10, 994], [36, 6]]}
  ],
  "traces": [
    {"timestamp_ms": 0, "latencies_ms": {"lookup": 8, "detail": 10}},
    {"timestamp_ms": 100, "latencies_ms": {"lookup": 9, "detail": 35}}
  ]
}
~~~

## JSON 输入

本地 UTF-8 文件，可带 BOM。各层拒绝重复键、缺失必填项和额外字段。
数值可用 JSON 数或十进制字符串，非负且小于 10^18，最多 12 位小数。
十进制字符串的整数部分为 1 至 18 个 ASCII 数字，可带负号表示负零，字符串内禁止空白。
JSON 数和十进制字符串均禁止科学计数法。禁止以布尔值或非有限值作为数值。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的控制字符。
整数允许零小数部分。时间单位为毫秒，每字节耗时单位为纳秒。

|字段|类型和约束|
|---|---|
|independent|必填布尔 true，明确接受调用间独立假设|
|calls|必填数组，1 至 32 个调用|
|calls[].id|唯一字符串，区分大小写，ASCII 字母开头，后接字母、数字、下划线或短横线，总长 1 至 64|
|calls[].payload_bytes|非负整数字节数|
|calls[].encode_ns_per_byte、decode_ns_per_byte|均必填，每字节编码、解码耗时|
|calls[].histogram|1 至 1000 个 [不含编解码的基础延迟, 正整数频数]，按延迟严格递增，代表离散观测值|
|p99_limit_ms|可选正数，拟议 / PENDING_POLICY_PARAM，省略则不设上限|
|traces|可选数组，1 至 10000 个同步请求|
|traces[].timestamp_ms|严格递增时间戳，可用相对时间|
|traces[].latencies_ms|对象，键与全部调用 ID 完全一致，值为同一请求中各路含编解码的端到端延迟|

## 算法和边界

1. 每次开销 = payload_bytes × (encode_ns_per_byte + decode_ns_per_byte) ÷ 1000000。每个基础延迟仅加一次开销。
2. 按平移后所有延迟点的有序并集对齐。各路 F(t) 为延迟 ≤ t 的累计频数除以本路总频数。
   首点前取 0，末点后取 1。独立时最大值的累计概率等于各路 F(t) 之积。
3. 所有 P99 取累计概率首次 ≥ 0.99 的观测点，不插值。模型用累计频数乘积与总频数乘积直接比较。
   同步样本按请求取最大值，再按等权经验分布求 P99，不重复加开销。
4. Decimal 计算，ROUND_HALF_UP。仅累计概率展示舍入至最多 12 位小数，判定使用未舍入值。

|判定量|小于|等于|大于|
|---|---|---|---|
|累计概率对 0.99|继续|首次命中即取值|首次命中即取值|
|同步 P99 对模型 P99|无告警|无告警|WARN TRACE_HIGHER|
|模型 P99 对已设上限|通过|通过|CRITICAL MODEL_LIMIT|
|同步 P99 对已设上限|通过|通过|CRITICAL TRACE_LIMIT|

告警可并存。成功默认返回 0。--strict-exit 遇 CRITICAL 返回 2，仅 WARN 或无告警返回 0。
输入或参数错误返回 1，错误写入标准错误流，不输出报告或堆栈回溯。

## JSON 输出

所有计算数值为无指数十进制字符串，去除小数末尾零，负零归零。

- title、policy、disclaimer 为标题、拟议标记和辅助工具声明。independent 为 true。
- p99_limit_ms 为上限，未设置时为 null。parallel_p99_ms 为模型并行最大值 P99。
- calls 数组依输入顺序含 id、overhead_ms、samples（总频数）、p99_ms（含开销）。
- max_cdf 数组按 ms 升序，每项含 ms 和 probability（累计概率）。
- trace 未提供时为 null，否则含 maxima（按输入顺序，每项含 timestamp_ms、max_ms）、
  p99_ms 和 delta_ms（同步 P99 减模型 P99）。
- alerts 数组每项含 level、code、message，依次检查 TRACE_HIGHER、MODEL_LIMIT、TRACE_LIMIT。

## Markdown 输出

`--format md` 按顺序展示模型 P99 和上限、同步对照、风险提示、单次调用及并行最大值累计分布。
单次调用表用行内代码显示调用 ID，保留 `A-_x_` 和 `A-x` 的字面差异。JSON 中的 id 保持原值。

## 局限与资源索引

仅适用于同时发起且等待全部完成的调用。共享资源、排队相关性和小样本会影响估算。
示例仅演示计算，不能证明实际性能或独立性。需自行核对采样窗口、载荷口径和样本代表性。

- engine.py 提供离线 CLI 与模拟数据。
- test_engine.py 在当前进程内运行标准库单元测试和 CLI 入口回归验证，不启动子进程。
