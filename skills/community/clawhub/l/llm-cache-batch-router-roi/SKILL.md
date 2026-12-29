---
name: llm-cache-batch-router-roi
display_name: "大模型 Prompt Caching 缓存命中收益、异步 Batch API 与大小模型级联路由 ROI 优化器"
version: "1.0.0"
description: "Compare rolling prefix cache, SLA-aware batch pricing and sequential model routing against realtime inference."
description_zh: "按同一实时大模型基准比较缓存保本率、可批处理请求量与级联成本和时延。"
---
# 大模型推理成本方案比较

适用于有固定前缀、可按时限分组或准备启用大小模型级联的工作负载。
仅供辅助测算，非最终审计结论。价格、折扣、时限、路由比例及告警阈值均为**拟议 / PENDING_POLICY_PARAM**，不代表实际报价或性能承诺。

## 使用示例

在本目录以 Python 3.10+ 运行。将下方 JSON 保存为 UTF-8 文件 `case.json`。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
成功返回 0。加 `--strict-exit` 后，存在 CRITICAL 返回 2，仅 WARN 或无告警仍返回 0。
输入或参数无效返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。严格模式演示返回 2。

```json
{
  "input_per_m": 5, "output_per_m": 20,
  "small_input_per_m": 1, "small_output_per_m": 4,
  "frontier_ms": 800, "small_ms": 200, "queue_ms": 86400000,
  "critical_loss_ratio": "0.1",
  "workloads": [{
    "id": "shared", "requests": 1000,
    "input_tokens": 2000, "output_tokens": 200, "prefix_tokens": 1600,
    "interval_ms": 3000, "ttl_ms": 300000,
    "write_x": "1.25", "read_x": "0.10", "reuse_ratio": "0.9",
    "sla_ms": 90000000, "easy_ratio": "0.7", "fallback_ratio": "0.2"
  }]
}
```

示例返回 0，无告警。基准 14，缓存节省 6.27172，批处理节省 7，级联节省 5.88，平均时延 492 ms。

## 输入契约

所有字段必填，拒绝重复键、多余字段和布尔数值。数值可用 JSON 数字或同形字符串，
限非负普通十进制，整数部最多 12 位、小数部最多 8 位，无指数、前导加号、冗余前导零或空格。负零按零处理。
比例用 0 至 1，时间均为毫秒，金额使用同一自选货币单位。

|根字段|含义与限制|
|---|---|
|input_per_m, output_per_m|实时大模型每百万输入、输出 token 正单价|
|small_input_per_m, small_output_per_m|小模型对应正单价|
|frontier_ms, small_ms|大、小模型单次正耗时|
|queue_ms|批处理排队耗时上界，可为零|
|critical_loss_ratio|缓存增支占实时基准的严重线，(0,1]|
|workloads|1 至 1000 个独立同质负载对象，按下表填写|

|负载字段|含义与限制|
|---|---|
|id|唯一、区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`|
|requests, input_tokens|请求总量、每次输入 token 数，正整数|
|output_tokens, prefix_tokens|每次输出、共享输入前缀 token 数，非负整数，前缀不超过输入|
|interval_ms, ttl_ms|固定到达间隔、滚动缓存有效期，均为正|
|write_x, read_x|未命中写入总倍率 ≥1，命中读取倍率 [0,1)|
|reuse_ratio|未过期时后续请求复用上一前缀的概率|
|sla_ms|端到端时限，允许零以检查冲突|
|easy_ratio, fallback_ratio|先走小模型的占比、其中再调用大模型的条件概率|

## 计算规则与边界

单次费用为输入、输出 token 数各乘对应单价后求和除以一百万。记大、小模型单次费用为 B、S，请求量为 N。
基准为 NB。三方案独立比较，节省额不可相加。使用 Decimal，金额不提前舍入，比率展示最多 12 位小数，ROUND_HALF_UP，告警按原值判断。

- 首次冷写，命中刷新 TTL，未命中替换前缀。有效时预期命中 H=(N−1)×reuse_ratio，写入 N−H。次数可为小数。
  前缀原价 P=prefix_tokens×input_per_m/1000000。增支=P×[(N−H)×(write_x−1)−H×(1−read_x)]。
  保本率=(write_x−1)/(write_x−read_x)。前缀为零时不读写，保本率为空，成本等于基准。
- 批处理按组分流，排队上限=sla_ms−frontier_ms。符合时整组输入和输出均按实时价的 50% 计费。
- 令 E=easy_ratio，F=fallback_ratio。级联每次期望成本=ES+(1−E+EF)B，平均时延按同式代入耗时。
  回退追加费用为每千次 1000×EF×B。最慢耗时只考虑概率大于零的路径，回退串行执行两次。

|条件|结果|
|---|---|
|间隔 < TTL / ≥ TTL|按复用概率计算 / 命中为零|
|缓存增支 ≤0 / 正且低于严重线金额 / ≥严重线金额|无告警 / WARN CACHE_LOSS / CRITICAL CACHE_LOSS|
|排队耗时 ≤ 上限 / > 上限|批处理 / 保留实时，负上限另报 CRITICAL SLA_CONFLICT|
|级联成本 > 基准 / ≤ 基准|WARN ROUTER_LOSS / 无成本告警|
|最慢路径 > SLA / ≤ SLA|WARN ROUTER_SLA / 无路径告警|

## JSON 输出

所有数值为无指数十进制字符串，节省=基准减方案成本。负值表示增支。

- 根对象含 policy、disclaimer、critical_loss_ratio、batch_rate（0.5）、queue_ms、rows、totals、alerts。
- rows 数组逐组含 id、baseline 和以下三个对象。
  - cache 含 prefix_ratio、hits、writes、hit_ratio、break_even_ratio、break_even_exact（精确分式文本，两项保本字段无前缀时为 null）、cost、savings。
  - batch 含 queue_cap_ms（允许负值表示实时也超时）、batch_requests、realtime_requests、cost、savings。
  - router 含 escalated_requests、fallback_tax_per_1k、cost_per_1k、mean_ms、worst_ms、cost、savings、savings_ratio（节省除以基准）。
- totals 汇总 baseline、cache_savings、batch_savings、router_savings、batch_requests、realtime_requests。
- alerts 为含 id、level、code、message 的对象数组，无告警时为空数组。

假定两模型使用相同 token 量。未计质量损失、路由器自身费用、并发、缓存容量、最低前缀门槛或多方案叠加折扣。上线前需核对报价并实测各路径时延和质量。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示和中文报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
