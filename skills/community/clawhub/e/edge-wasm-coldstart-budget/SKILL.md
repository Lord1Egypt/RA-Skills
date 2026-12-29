---
name: edge-wasm-coldstart-budget
display_name: "边缘函数 / WebAssembly Worker 冷启动耗时、内存上限与子请求（Subrequest）配额审计器"
version: "1.0.0"
description: "Audit bundle, CPU, heap, fan-out and recursion limits and estimate monthly edge costs from traces."
description_zh: "发布前核对边缘配额，排查循环调用，对比冷热尾延迟与区域容器月费。"
---
# 边缘 Worker 冷启动与配额审计

所有默认及自定义上限、计价假设均为**拟议 / PENDING_POLICY_PARAM**。
仅为辅助工具，结果不构成最终审计结论或实际账单。使用脱敏数据，发布前核对实际套餐。

## 使用示例

在技能目录下使用 Python 3.10+。以下 JSON 可保存为 input.json。

```json
{
  "bundle": {"compressed_mb": 1, "uncompressed_mb": 4},
  "limits": {"cpu_ms": 50},
  "pricing": {"monthly_requests": 1000000, "request_price": "0.000001", "cpu_ms_price": "0.000002", "regional_monthly": 30},
  "traces": [
    {"id":"a","start_ms":0,"cold":false,"latency_ms":8,"cpu_ms":4,"heap_mb":64,"fetch":1,"kv":2,"d1":0,"self_calls":0,"depth_limit":null},
    {"id":"b","start_ms":10,"cold":true,"latency_ms":62,"cpu_ms":12,"heap_mb":128,"fetch":47,"kv":2,"d1":1,"self_calls":1,"depth_limit":3}
  ]
}
```

```text
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

首例无告警，冷启动 50%，P99 差 54 ms，边缘月费 17 元，节省 13 元。
内置演示为合成超限场景。--input PATH 与 --demo 必选其一，PATH 为 - 时读标准输入。
--format json|md 默认 json。Markdown 表格和告警中的调用 ID 均用行内代码显示，保留 `_a_` 等标识的原文。
CLI 生成报告后默认返回 0。启用 --strict-exit 时，任一 CRITICAL（含跨字段数值冲突）返回 2，无告警或仅 WARNING 返回 0。
输入或参数错误优先于告警，写入标准错误并返回 1，不输出报告。-h 或 --help 查看帮助。

## 输入字段

UTF-8 JSON，允许 BOM。除 limits 外均必填，不接受重复键、额外字段或键名及字符串值中的 C0、DEL、C1 控制字符。
数值用非负普通十进制数或字符串，整数部分 1 至 24 位，小数部分可有 1 至 18 位。
允许负零并归零。JSON 数字和数值字符串均禁止指数及非有限值，数值字符串不允许空白，布尔值不能代替数值。整数允许全零小数。

- bundle 对象含 compressed_mb、uncompressed_mb，分别为 WASM/JS 总包压缩和原始 MB，均为正。
- limits 可部分覆盖下表同名上限，subrequests 为非负整数，其余为正数。MB 按十进制计。
- pricing 对象含 monthly_requests（月请求整数）、request_price（元/次）、cpu_ms_price（元/CPU 毫秒）、regional_monthly（区域容器同口径月费，元）。
- traces 为非空调用对象数组。id 为区分大小写的唯一标识，仅限 ASCII 字母、数字、下划线和短横线，共 1 至 64 字符。
- 每条调用的 start_ms 为同一时间基准的开始毫秒数，数组按此值非递减，逆序属于输入错误。cold 为布尔值，latency_ms 为总耗时，cpu_ms 为单线程 CPU 耗时，heap_mb 为堆峰值。
- fetch、kv、d1 为互斥的出站操作整数计数。self_calls 为 fetch 中直接递归自调用次数，取整数。depth_limit 为已生效的正整数递归深度上限，null 表示无保护。

## 规则与边界

下表各行仅在左值大于右值时触发数值冲突，等于或小于均通过。CLI 保留所有冲突和独立配额告警，按原始样本计算统计与费用。存在冲突时请先核对数据再使用估算结果。

|左值（actual）|右值（limit）|CRITICAL 代码|范围|
|---|---|---|---|
|compressed_mb|uncompressed_mb|COMPRESSED_EXCEEDS_ORIGINAL|整体|
|cpu_ms|latency_ms|CPU_EXCEEDS_LATENCY|逐次|
|self_calls|fetch|SELF_CALLS_EXCEED_FETCH|逐次|

例如将示例第二条调用的 cpu_ms 改为 63，保持 latency_ms 为 62，同时将 compressed_mb 改为 2。严格模式返回 2，报告同时列出 CPU 时间冲突、CPU 逐次及分位数超限和压缩包超限。
直接调用 Python 函数 `calculate(data)` 时，默认对数值冲突抛出 ValueError。用 `calculate(data, raise_on_conflict=False)` 可取得与 CLI 相同的报告。

|拟议上限|默认值|小于或等于|大于时的 CRITICAL 代码|
|---|---:|---|---|
|compressed_mb|1|通过|compressed_mb|
|uncompressed_mb|10|通过|uncompressed_mb|
|heap_mb|128|通过|heap_mb（逐次）|
|cpu_ms|10|通过|cpu_ms（逐次）、cpu_p95_ms、cpu_p99_ms（各自比较）|
|subrequests|50|通过|subrequests（逐次 fetch + kv + d1）|

超限提示部署失败或运行中止风险。self_calls 大于零且 depth_limit 为 null 时触发
UNBOUNDED_SELF_CALL（CRITICAL 循环计费风险）。只审计结构化声明，不推断源码、间接环路或保护有效性。
分位数取升序第 ceil(样本数 × 百分位 / 100) 项，从 1 起算。缺任一组触发 MISSING_COHORT（WARNING），
缺失组 P99 与差值为 null。冷热差为观测差，不能单独证明初始化开销。

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记及辅助工具声明。limits 为完整生效上限，pricing 回显输入计价。
- metrics 含 compressed_mb、uncompressed_mb、peak_heap_mb、cpu_p95_ms、cpu_p99_ms、samples（调用数）、cold_count、cold_pct（冷调用占比，百分数）、cold_p99_ms、warm_p99_ms（分组总耗时）、delta_ms（冷减热）。
- invocations 按输入顺序列出 id、subrequests。
- monthly 含 request_fee（月请求数乘单次价）、cpu_fee（月请求数乘样本平均 CPU 毫秒乘毫秒价）、edge（两费合计）、regional（区域月费）、savings（区域减边缘，可负）。假定样本代表月流量，包含超限样本，不含免费额度、阶梯价及网络费。
- alerts 为数组，每项含 level、code、id（整体为 null）、actual（实测值或自调用数）、limit（配额上限或冲突表中的右值）。无深度保护时 limit 为 null，缺组时 actual 和 limit 均为 null。
- 所有输出数值为普通十进制字符串，去除小数末尾零。金额和百分比独立按 ROUND_HALF_UP 舍入至两位，合计与差额使用未舍入值。

## 资源索引

- engine.py 提供离线审计和演示。
- test_engine.py 提供标准库单元测试和命令行验证。
