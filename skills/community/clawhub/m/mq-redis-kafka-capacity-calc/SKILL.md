---
name: mq-redis-kafka-capacity-calc
display_name: "Redis 内存/分片与 Kafka/MQ 分区容量、消费积压追平时间及磁盘留存核算器"
version: "1.0.0"
description: "Size Redis RAM, message retention and partitions, and estimate consumer catch-up time offline."
description_zh: "离线估算 Redis 分片与内存、消息留存磁盘与分区数、消费积压追平时间。"
---
# Redis 内存/分片与 Kafka/MQ 分区容量、消费积压追平时间及磁盘留存核算器

用于扩容评审、方案比选与消费积压排查。仅为容量规划辅助工具，不构成最终审计结论。
所有默认值、配置阈值和告警判据均为 **拟议 / PENDING_POLICY_PARAM**。示例为模拟数据。

## 使用示例

Python 3.10+，在技能目录运行。将下方 JSON 保存为 `input.json`。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
正常返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 仍返回 0。
参数或输入错误写入标准错误并返回 1。`-h` 或 `--help` 查看帮助。

```json
{
  "redis": [
    {"id":"cache","key_count":1000,"avg_payload_bytes":90,"overhead_bytes":10,
     "shards":2,"maxmemory_bytes":60000,"eviction_policy":"allkeys-lru","cow_factor":2,"replicas":1}
  ],
  "mq": [
    {"id":"stream","system":"Kafka","peak_msg_rate":1000,"avg_msg_bytes":500,
     "retention_sec":3600,"replication_factor":2,"brokers":3,"compression_ratio":2,
     "safety_margin":"0.2","per_partition_produce_mbps":3,
     "per_partition_consume_mbps":2,"max_partitions_per_broker":4}
  ],
  "lag": [
    {"id":"reader","lag_messages":600,"produce_rate":1000,"drain_rate":1020}
  ]
}
```

示例应返回 0，集群内存 520000 B，磁盘 2160000000 B，最少 2 个分区，30 秒追平。

## JSON 输入

UTF-8 对象至少提供 `redis`、`mq`、`lag` 之一，各为非空对象数组。拒绝未知字段和重复键。
每行必填全局唯一、区分大小写的脱敏 `id`，格式 `[A-Za-z][A-Za-z0-9_-]{0,63}`。
数值用 JSON 数字或普通十进制字符串，拒绝布尔、非有限值。范围 0 至 10²⁴，
Decimal 指数限 -12 至 24，负零归零。以下字段除标明可选外均必填。

|组|字段|单位及约束|
|---|---|---|
|redis|key_count，shards，maxmemory_bytes|键总数为非负整数，主分片数、单片逻辑上限 B 为正整数|
|redis|avg_payload_bytes，overhead_bytes|单键键值合计平均 B > 0，另加结构开销 B ≥ 0|
|redis|mem_fragmentation_ratio，cow_factor，replicas|可选，碎片倍数 ≥ 1 默认 1.3，RDB/AOF 写时复制倍数 [1,2] 默认 1，每主额外副本非负整数默认 0|
|redis|eviction_policy|可选，缺失、null 或空白触发告警。支持 noeviction、allkeys-lru、allkeys-lfu、allkeys-random、volatile-lru、volatile-lfu、volatile-random、volatile-ttl|
|mq|system|Kafka、RocketMQ 或 RabbitMQ|
|mq|peak_msg_rate，avg_msg_bytes，retention_sec|峰值条/秒 ≥ 0，平均消息 B、留存秒数均 > 0|
|mq|replication_factor，brokers，max_partitions_per_broker|正整数，含主总份数 ≤ Broker 数，末项为每台分区副本上限|
|mq|per_partition_produce_mbps，per_partition_consume_mbps|单分区生产、消费能力均 > 0，Mbps 为每秒百万比特|
|mq|compression_ratio，safety_margin|可选，原始/压缩体积比 > 0 默认 1，余量比例 ≥ 0 默认 0，0.2 表示 20%|
|mq|target_mbps，partitions|可选，目标 ≥ 0 默认原始峰值 Mbps，计划分区为正整数默认最少分区数|
|lag|lag_messages，produce_rate，drain_rate|积压条数为非负整数，生产、消费速率均为非负条/秒|

## JSON 输出与规则

顶层 `policy` 为拟议标记，`disclaimer` 为辅助工具声明。`redis`、`mq`、`lag` 均为数组，
未输入的组输出空数组。每行保留 `id`。`alerts` 为告警数组，每项含 `id`、`level`、`code`、`message`。
数值输出为无指数十进制字符串，循环小数用最简分数字符串。Decimal 精度 320，ROUND_HALF_UP，
分配数量按商和余数向上取整。Markdown 按同一结果展示。

- Redis 回显 `maxmemory_bytes`、`shards`、`eviction_policy`（缺失为 null）、`mem_fragmentation_ratio`、`cow_factor`。
  令 S 为平均键值与开销之和，`logical_bytes` = 键数 × S，`busiest_bytes` = ceil(键数 / 分片数) × S。
  单片安全键数 K = ceil(上限 / S) − 1，`min_shards` = ceil(键数 / K)，空集为 0，有键且 K 为 0 时为 null。
  `copies` = 1 + replicas。`node_ram_bytes` 为最满分片逻辑量乘碎片及写时复制倍数，
  `total_ram_bytes` 为逻辑总量乘相同倍数再乘总份数。
- MQ 回显 `system`、`compression_ratio`、`safety_margin`、`target_mbps`、`partitions`、`max_partitions_per_broker`。
  令 R = peak_msg_rate × avg_msg_bytes，`peak_mbps` = R × 8 / 1000000。
  `disk_bytes` = R × retention_sec × replication_factor × (1 + safety_margin) / compression_ratio。
  `min_partitions` 取目标分别除以单分区生产和消费能力后的较大值向上取整，至少 1。
  `busiest_broker_partitions` = ceil(计划分区 × 总份数 / Broker 数)。
- Lag 回显 `lag_messages`，`net_rate` = 消费速率 − 生产速率。正值时 `catch_up_sec` = 积压 / 净速率，
  否则为 null，即使当前零积压也提示没有追平能力。

|code|触发条件|level|
|---|---|---|
|MISSING_POLICY|未提供有效配置值（未知策略名作输入错误）|CRITICAL|
|MAXMEMORY|最满分片逻辑量 ≥ 单片上限|CRITICAL|
|TARGET_CONFLICT|目标 < 峰值|CRITICAL|
|PARTITION_SHORTAGE|计划 < 最少分区|CRITICAL|
|OVER_PARTITIONED|单台最多副本 > 单台上限|WARNING|
|NO_CATCH_UP|净速率 ≤ 0|CRITICAL|

假设键大小一致、分片与副本均衡、速率恒定。RocketMQ 和 RabbitMQ 按等效并行队列建模。
未计热点、操作系统、索引、日志段回收延迟和故障转移，部署前需以实际压测复核。

## 资源索引

- `engine.py` 离线命令行与内置演示
- `test_engine.py` 标准库单元测试与命令行回归
