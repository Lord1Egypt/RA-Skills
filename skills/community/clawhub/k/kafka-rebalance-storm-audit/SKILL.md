---
name: kafka-rebalance-storm-audit
display_name: "Kafka 消费者组再均衡风暴（Rebalance Storm）、心跳超时耦合与分区粘性分配审计器"
version: "1.0.0"
description: "Audit one Kafka group's timeout budget, membership, rebalance churn and partition balance offline."
description_zh: "离线检查单组心跳余量、批内超时活锁、全组暂停风险、静态成员、再均衡频率与分区偏斜。"
---
# 使用示例

在技能目录运行。使用脱敏配置、同一组的完整事件窗口和一次分区快照。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md` 默认 json。
输入或参数无效时错误写入 stderr，退出 1。成功默认退出 0，启用 `--strict-exit` 后仅 CRITICAL 退出 2。
前两条命令分别退出 2、0。以下 sample.json 退出 0，状态 OK，所需轮询预算 1500 ms，均衡分 100。

```json
{
  "config": {
    "heartbeat.interval.ms": 3000,
    "session.timeout.ms": 9000,
    "max.poll.interval.ms": 1500,
    "max.poll.records": 100,
    "group.initial.rebalance.delay.ms": 0,
    "partition.assignment.strategy": "CooperativeStickyAssignor"
  },
  "p99_record_process_ms": "10.0",
  "members": [
    {"member_id":"m1","partitions":3,"group.instance.id":"s1"},
    {"member_id":"m2","partitions":2,"group.instance.id":"s2"}
  ],
  "start_ms": 0,
  "end_ms": 3600000,
  "events": [{"event_id":"e1","timestamp_ms":1000}],
  "policy": {"safety_factor":"1.5","large_group_size":10,"storm_per_hour":6,"max_partition_gap":1}
}
```

## 输入约定

UTF-8 JSON 对象。字段如示例，除下述可选项外均必填。拒绝重复键、多余字段。
数值用普通十进制数或字符串，整数部分最多 20 位，小数最多 12 位，整数允许全零小数。
禁用指数、非有限值、布尔值及负数，负零按零处理。ID 为非空字符串，无首尾空白、
C0/DEL/C1、行段分隔符或孤立代理码点，同类 ID 各自唯一。

- config 前四项为正整数。可选 group.initial.rebalance.delay.ms 为非负整数，缺失触发提醒。
  partition.assignment.strategy 填单个生效短类名，仅支持 RangeAssignor、RoundRobinAssignor、StickyAssignor、CooperativeStickyAssignor。
- p99_record_process_ms 为正数，表示单条处理耗时的 P99 毫秒值。
- members 为非空数组。partitions 是成员分区数，非负整数，总和须为正。可选 group.instance.id 缺失代表动态成员。
- start_ms、end_ms 为非负整数，前者严格小于后者。events 数组可空，每次组级再均衡只记一条，
  timestamp_ms 为同一时间基准下的整数毫秒，按非降序排列，窗口左闭右开。
- policy 对象及其各字段可选，示例列出全部默认值。safety_factor ≥ 1，storm_per_hour ≥ 0，
  large_group_size 和 max_partition_gap 为正整数。

## 判定边界

所有审计阈值（含默认值和覆盖值）均为**拟议 / PENDING_POLICY_PARAM**。只对下表条件告警，按原值比较。

|代码|触发条件|级别|
|---|---|---|
|HEARTBEAT_RATIO|心跳间隔 × 3 > 会话超时|CRITICAL|
|POLL_LIVELOCK|轮询上限 < 单批记录上限 × 单条 P99 × safety_factor|CRITICAL|
|MISSING_DELAY|未提供初始等待时间，显式 0 通过|WARNING|
|EAGER_LARGE_GROUP|成员数 ≥ large_group_size 且使用前三种全量分配器之一|WARNING|
|DYNAMIC_MEMBERS|至少一人未配置静态 ID|WARNING|
|REBALANCE_STORM|平均每小时次数或滚动一小时峰值 > storm_per_hour|CRITICAL|
|PARTITION_SKEW|最多与最少分区数之差 > max_partition_gap|WARNING|

平均每小时次数 = 事件数 × 3600000 / 窗口毫秒数。峰值取各事件时刻 t 的 (t−3600000,t] 内最大次数，空数组取 0。
短窗口也折算平均频率，可能放大偶发事件。将分区总数除以成员数，按当前分区数降序给每人分配商，
前余数名各多一个。累加超过目标的分区数得到理论最少搬移数。均衡分 = 100 × (总数 − 搬移数) / 总数。

## 输出约定

JSON 所有数值均为普通十进制字符串，去除小数末尾零。频率均值和分数按 ROUND_HALF_UP 保留至多四位小数。

- title、disclaimer、policy_tag、assignor 为字符串。policy 含上述四个生效参数。status 取最高级别 CRITICAL、WARNING 或 OK。
- timeouts 含 heartbeat_ms、session_ms、poll_ms、required_poll_ms、initial_delay_ms（缺失为 null）。
- churn 含 duration_ms、events（次数）、peak_hour、average_per_hour。
- balance 含 members、static_members、total、minimum、maximum、gap、moves、balance_score。
- alerts 为数组，每项含 level、code、message 三个字符串，无风险时为空。md 输出中文摘要、指标表与建议。

本辅助工具不构成最终审计结论。批次预算仅用于估计风险，不能证明发生驱逐或活锁。
均衡分假设所有成员可接收全部分区，未考虑订阅差异或实际负载。单次快照无法证明跨轮粘性。
不连接集群，不解析原始日志，不估算磁盘或吞吐容量。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 与演示数据。
- `test_engine.py` 提供边界和命令行回归测试。
