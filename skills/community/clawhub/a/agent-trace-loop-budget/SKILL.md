---
name: agent-trace-loop-budget
display_name: "AI Agent 工具调用链死循环检测、Token 成本归因与端到端延迟瓶颈剖析器"
version: "1.0.0"
description: "Profile serial agent traces for cycles, runaway retries, token waste, spend and latency."
description_zh: "离线分析串行执行轨迹，定位重复调用、无退避重试、预算超支和延迟瓶颈。"
---
# AI Agent 工具调用链死循环检测、Token 成本归因与端到端延迟瓶颈剖析器

适用于回放已脱敏的单会话日志、核对费用和排查超时。仅供辅助分析，不构成最终审计或结算依据。
所有默认和自定义阈值、示例单价均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录执行，Python 3.10+，仅用标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input trace.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 json。
有效输入默认退出 0。加 `--strict-exit` 后任一 CRITICAL 退出 2，正常或仅 WARN 退出 0。
输入或参数错误退出 1，错误写入标准错误。演示首条命令退出 2。下例退出 0。

```json
{
  "pricing": {"m": {"prompt": 2, "cached_prompt": "0.2", "completion": 6, "reasoning": 8}},
  "policy": {"budget": "0.00108", "sla_ms": 100},
  "steps": [
    {"id":"s1","agent":"root","depth":0,"kind":"llm","status":"ok","start_ms":0,"end_ms":60,
     "model":"m","ttft_ms":12,"tokens":{"prompt":400,"cached_prompt":100,"completion":30,"reasoning":10}},
    {"id":"s2","agent":"root","depth":0,"kind":"tool","status":"ok","start_ms":70,"end_ms":100,
     "tool_name":"lookup","args":{"key":"item"},"retry":false}
  ]
}
```

预期 540 Token，费用 0.00108，端到端 100 ms，P50 为 45 ms，瓶颈 s1，无预警。

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝重复键、缺失必填项及未声明字段。
数值字段允许普通十进制数或同格式字符串，整数和小数部分各最多 18 位，非负，负零归零。
不接受布尔代数值、指数、非有限值。标识符限 1 至 64 个 Unicode 字母数字、下划线、点或短横线。

- 根对象必填 pricing（模型标识符到单价对象，纯工具可为空）、steps（1 至 2000 步），可选 policy 对象。
- 每步必填唯一 id、agent（均为标识符）、depth（非负整数）、kind（llm 或 tool）、
  status（ok 或 error）、start_ms、end_ms。可选 retry 为布尔，默认 false，表示该步是重试。
  同一时间基准，起点不得早于前一步终点，终点不得早于起点，允许零耗时。
- llm 另必填 model（已定价标识符）、ttft_ms（不超过步长）、tokens。
  tokens 和每个单价对象均须包含 prompt、cached_prompt、completion、reasoning 四项，
  分别为未缓存提示、缓存提示、普通输出和推理，互不重叠。数量为整数，单价按每百万 Token 同一币种计。
  费用为四项数量乘对应单价之和除以一百万，逐步精确累加。
- tool 另必填 tool_name（标识符）、args（对象）。工具自身 Token 和费用为零。
  args 可嵌套 JSON，根深度 0，最深 32，数字允许负值但沿用位数与记法限制。
  递归忽略对象键序，数字按值比较，保留数组顺序、字符串原文及类型差异。报告不回显 args。

## 判定边界

policy 各键均可省略。下表全部为拟议 / PENDING_POLICY_PARAM。

|键|默认|边界和告警|
|---|---:|---|
|max_steps|100|正整数，首次步序号大于上限报 MAX_STEPS|
|max_depth|8|非负整数，每步深度大于上限报 MAX_DEPTH|
|repeat_limit|3|整数至少 2，连续同签名第 2 次先 WARN，达到阈值报 REPEAT，阈值为 2 时直接严重|
|error_limit|3|整数至少 2，连续快速同名工具失败达到阈值报 RETRY_STORM|
|backoff_ms|100|相邻工具起点减前次终点严格小于此值才算快速，等于或超过则重新计数|
|budget|1|累计费用首次严格超过报 BUDGET|
|sla_ms|30000|端到端严格超过报 SLA（WARN），等于达标|

- 除标明 WARN 外，上表告警为 CRITICAL。每个 error 另报 STEP_ERROR（WARN）。
- 仅在 agent 和 depth 连续不变的区段比较工具序列，略过中间 llm，时间差仍计入。
  签名为工具名和规范化参数。A、B 签名不同，ABA 报 PING_PONG（WARN）。
  任意含不同签名的块连续出现两遍（如 ABAB、ABCABC）报 CYCLE（CRITICAL），每个结束点报最短周期。
  单一签名按 repeat_limit 处理。失败计数允许参数变化，成功、换工具或足够退避会中断。
- 疑似浪费取并集，每步最多计一次。error、显式 retry 计本步。
  连续重复从第二次起、快速连续失败从第二次起、重复块的第二遍均计入，
  含前一工具结束后到对应重复调用之间的决策步。单独 ABA 不推断浪费。
  合法轮询也可能命中，需结合业务复核。
- 串行关键路径为首步起点至末步终点。编排为步间空档，生成是 llm 耗时扣除 TTFT 的余量，
  包括无法拆分的模型侧等待。无并行 DAG 推断。分位数按排序后零基位置 (n−1)×q 线性插值，
  最慢步骤并列取首个。占比按 ROUND_HALF_UP 保留至百分比小数两位，零总时长全为零，舍入后之和可能偏离 100%。

## 输出结构

JSON 所有数值为普通十进制字符串，去掉无意义尾零。Markdown 汇总同一结果。

- policy_tag、disclaimer 为政策标记及免责声明，policy 为生效配置，pricing 为输入单价。
- steps 按原序输出 id、agent、depth、kind、status、retry、start_ms、end_ms、
  name（模型或工具名）、duration_ms、ttft_ms（工具为零）、tokens、total_tokens、cost、
  waste_reasons（数组，可含 error、retry、loop、rapid_retry，空数组表示未计浪费）。
- total 为会话汇总，by_model 和 by_agent 按模型及代理标识符映射到同结构汇总。
  每份含 tokens、total_tokens、cost、wasted_tokens、wasted_total、wasted_cost，
  两个分类数量对象沿用输入四键。
- latency 含 elapsed_ms、sla_met（布尔）、p50_ms、p90_ms、p99_ms、bottleneck_id、
  parts_ms 和 shares_pct，后两者均含 ttft、tool、overhead、generation。
- alerts 为数组，每项含 level（WARN 或 CRITICAL）、code（见上文）、step_id（SLA 关联末步）、
  period（仅 CYCLE 为工具调用周期长度，其余 null）。

## 资源索引

- `engine.py` 提供离线命令行和内置演示。
- `test_engine.py` 覆盖计算、校验与命令行回归。
