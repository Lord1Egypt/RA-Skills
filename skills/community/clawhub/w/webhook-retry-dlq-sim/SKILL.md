---
name: webhook-retry-dlq-sim
display_name: "Webhook 与事件总线幂等键校验、指数退避抖动重试风暴与死信队列（DLQ）积压仿真器"
version: "1.0.0"
description: "Audit delivery controls and simulate retry traffic, dead letters and throttled redrive offline."
description_zh: "核查 Webhook 与消息消费者的幂等、验签及重试策略，推演下游中断后的流量和回放耗时。"
---
# Webhook 与事件总线投递审查

适用于接入评审、故障演练及死信回放前的容量估算。所有策略阈值与配置均为**拟议 / PENDING_POLICY_PARAM**。
仅供离线仿真与辅助核查，不构成最终审计结论或生产容量承诺。

## 使用示例

在技能目录使用 Python 3.10+，将下方 JSON 保存为 case.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 和 `--input <path.json>`。可选 `--format json|md` 默认 json。
`--strict-exit` 使任一 CRITICAL 返回 2，正常或仅 WARN 返回 0。未启用时有效输入均返回 0。
参数或输入无效返回 1，错误写入标准错误。可用 `-h` 或 `--help` 查看帮助。

```json
{
  "baseline_rps": 10,
  "outage_s": 60,
  "max_retries": 2,
  "base_delay_s": 4,
  "multiplier": 2,
  "timeout_s": 1,
  "capacity_rps": 50,
  "event_bytes": 512,
  "redrive_rps": 50,
  "consumer": {
    "deduplicate": true,
    "verify_hmac": true,
    "jitter": true,
    "replay_window_s": 300,
    "retry_statuses": [408, 429, 500, 599]
  },
  "logs": [
    {"received_s": 10, "timestamp_s": 9, "event_id": "evt-A", "hmac": "sig-A"}
  ]
}
```

示例无告警，秒峰值 30 RPS，放大 3 倍。490 条死信占 250880 字节，从第 69 秒开始按 40 RPS 回放需 13 秒。
内置演示含缺键、永久错误重试及过载，严格模式返回 2。

## 输入契约

UTF-8 JSON 对象，可带 BOM。除标明可选的字段外均必填，拒绝多余字段与重复 JSON 键。
数值接受 JSON 数字或普通十进制字符串（整数部分最多 12 位，无多余前导零，小数最多 3 位），禁止布尔值、非有限值。
区间含端点，默认要求整数，标注小数的字段精度为千分之一。负零按零处理。

|根字段|范围及含义|
|---|---|
|baseline_rps|1–1000000，每秒新事件数|
|outage_s|0–86400，连续故障秒数|
|max_retries|0–20，不含首次投递|
|base_delay_s|1–86400，初次退避秒数|
|multiplier|1–10 小数，退避倍数|
|timeout_s|1–3600，每次失败的超时秒数|
|capacity_rps|1–10000000 小数，下游容量|
|event_bytes|1–1000000000，每条死信的字节数|
|redrive_rps|0.001–1000000 小数，回放速率上限|
|consumer|消费者对象，见下文|
|logs|1–1000 个不同事件的抽样对象，按接收时间非递减排列|

consumer 的 deduplicate、verify_hmac、jitter 分别为去重、验签、抖动布尔开关。
retry_statuses 为不重复的 400–599 整数数组，可空。可选 replay_window_s 为 0–86400 小数秒，缺省按 0 处理。

logs 每项必填 received_s，范围 0–9999999999 小数秒。可选 timestamp_s 为同一时基的签名时间，范围 0 至 received_s。
可选 event_id、hmac 为 1–256 位脱敏标记，仅允许 ASCII 字母、数字及 `_.:=+/-`，event_id 区分大小写且不可重复。
三项可选样本字段缺失或为 null 均触发告警，空串与纯空白标记同样视为缺失。仅检查标记存在性，不接收密钥、不验证签名真伪。

## 确定性规则与边界

每个整数秒固定产生一批事件。投递开始时刻落在 [0, outage_s) 的请求一律超时，恢复时刻及之后立即成功。
第 k 次重试从上次开始时刻增加 timeout_s 和退避秒数。退避为 base_delay_s × multiplier^(k−1) × 分组系数，
按 ROUND_HALF_UP 取整且至少 1 秒。无抖动时系数为 1。启用时每批向下取半的事件系数为 0.5，其余为 1，后续保持分组。
这是双组近似，低流量或短延迟下可能重合。状态码列表仅用于策略核查，仿真假定超时可重试。

按整分钟汇总至重试尾流和最终失败超时结束，至少一行，末分钟补足正常基线。用未舍入秒峰值判定风险。
重试尾流超过 604800 秒的场景拒绝。容量仅用于告警与回放估算，未模拟二次故障、排队、随机延迟或存储额外开销。

|条件|结果|
|---|---|
|秒峰值超过基线 3 倍或超过容量，等于时不触发|CRITICAL RETRY_STORM 或 OVER_CAPACITY|
|关闭去重或验签|CRITICAL NO_DEDUP 或 NO_HMAC|
|缺少事件键、签名或时间戳|CRITICAL MISSING_EVENT_ID、MISSING_HMAC 或 NO_TIMESTAMP|
|窗口为 0 或缺省，窗口大于 300 秒|分别为 CRITICAL NO_WINDOW、WARN LONG_WINDOW|
|样本年龄大于正窗口，等于时通过|CRITICAL STALE|
|允许重试且关闭抖动|WARN SYNC_RETRY|
|允许重试且列表含 400、401、404|CRITICAL PERMANENT_RETRY|
|允许重试且含其余 4xx，408、429 除外|WARN REVIEW_4XX，5xx 不告警|
|有死信且容量不高于基线|CRITICAL REDRIVE_BLOCKED|

## JSON 输出

- policy、disclaimer 为策略标签与辅助工具声明。capacity_rps、peak_rps、amplification 为容量、全程秒峰值与峰值除以基线。
- minutes 数组每行含从 1 起的整数 minute，分钟平均 new_rps、retry_rps、total_rps 和该分钟的秒峰值 peak_rps。
- dlq 对象的 count 为最后一次仍失败的事件数，storage_bytes 为条数乘 event_bytes。start_s 为故障恢复、尾流结束和最后死信入队均完成的秒边界。
  safe_rps 取回放上限与非负剩余容量的较小值，假设匀速回放。duration_s 为条数除以安全速率向上取整的秒数，空队列为 0，有积压且无余量为 null。
- alerts 数组每项含字符串 level（WARN 或 CRITICAL）、code、message。无告警时为空数组。
- 除 minute 和上述 null 外，所有数值输出为普通十进制字符串，均值和放大倍数按 ROUND_HALF_UP 保留至多 9 位小数。

## 资源索引

- `engine.py` 离线 CLI、内置演示及中文报告
- `test_engine.py` 边界、逐事件对照、文档示例与 CLI 测试
