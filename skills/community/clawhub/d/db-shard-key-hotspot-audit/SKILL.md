---
name: db-shard-key-hotspot-audit
display_name: "分布式数据库分库分表 Sharding Key 热点倾斜、跨分片广播放大与扩容迁移量审计器"
version: "1.0.0"
description: "Audit observed shard skew, scatter-gather traffic, 2PC share and expansion movement offline."
description_zh: "上线或扩容前，按逐键观测记录比较候选分片键，核算广播、分布式事务与迁移量。"
---
# 使用示例

在本技能目录使用 Python 3.10+，仅需标准库。演示为虚构数据。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json
```

必选且互斥的来源为 `--demo` 或 `--input <path>`（UTF-8 JSON）。
仅当 `--input` 的参数恰为 `-` 时读取标准输入。读取名为 `-` 的文件时，请使用 `./-`、绝对路径或 Windows 下的 `.\-`。文件读取失败时返回 1，不回退到标准输入。
`--format json|md` 默认 json。输入或参数错误返回 1，错误写入 stderr。
成功默认返回 0，加 `--strict-exit` 时任一候选出现 CRITICAL 返回 2，仅 WARN 仍返回 0。

将下列内容保存为 sample.json。应得到缺键 25%、放大 1.25 倍、2PC 占 25%。
取模迁移 1 键共 3 GB，一致性哈希迁移 1 键共 3 GB。

```json
{
  "n": 2, "m": 3, "chosen": "tenant",
  "candidates": [{
    "name": "tenant", "routing": "modulo", "monotonic_writes": false, "bounds": [],
    "keys": [
      {"value": 1, "hash": 1, "rows": 10, "qps": 30, "gb": 1},
      {"value": 2, "hash": 2, "rows": 30, "qps": 10, "gb": 3}
    ]
  }],
  "patterns": [
    {"id": "point", "equal_keys": ["tenant"], "qps": 30, "transaction": "local"},
    {"id": "batch", "equal_keys": [], "qps": 10, "transaction": "2pc"}
  ],
  "ring": [{"token": 0, "shard": 0}, {"token": 1, "shard": 1}, {"token": 2, "shard": 2}]
}
```

## 输入约束

示例逐层列出所有必填字段，不允许额外字段或重复 JSON 属性。
数值范围为 0 至 20 个 9，最多 9 位小数（含末尾零），负零归零。有限 JSON 数允许科学计数法，按展开后的小数位数校验。
尾数为零时也按此规则校验。正指数消去全部小数位时，无论指数多大，结果均按 0 处理。例如 `-0.0000000000e1` 剩 9 位小数，允许用于非负字段，`0e-10` 有 10 位小数，拒绝。
数字字符串只接受普通十进制写法（可带负号，整数部分 1–20 位），不接受科学计数法。
字段名和字符串值均不允许 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括转义后解码得到的字符。
标识符匹配 `[A-Za-z_][A-Za-z_0-9]{0,63}`，区分大小写，保留字 NaN、Inf、Infinity 的任意大小写禁用。

- n、m 为整数，2 ≤ n < m ≤ 4096。chosen 精确引用 candidates 中唯一的 name。
- candidates 有 1–32 项。routing 为 modulo 或 range。monotonic_writes 必须是布尔值，表示存在单调追加写入。
  modulo 的 bounds 必须为空，按 hash % n 路由。range 的 bounds 为严格递增的 n−1 个整数上界，等于上界归左侧，末片无上界。
- 每个 keys 含 1–100000 条不同键的汇总。value 为候选内唯一的整数键值或保序编码，hash 为同一哈希空间内预先计算的整数，可碰撞。
  rows 是正整数，qps 是非负访问频率，gb 是该键全部数据的正 GB 数。各候选独立统计，比较时应使用相同观测窗口。
- patterns 有 1–100000 项，id 唯一，qps 为正。equal_keys 为 0–128 个不重复的等值定位列标识符，不解析 SQL。
  transaction 为 none（不计事务）、local 或 2pc。每次事务只计一个代表请求，事务类型由调用方提供，单条查询路由与整笔事务参与者分别统计。
- ring 有 1–100000 项，整数 token 严格递增，整数 shard 覆盖 0 至 m−1，允许虚拟节点。同一分片可有多个 token。

## 输出与规则

JSON 数值统一为普通十进制字符串。比值和百分数使用 Decimal、ROUND_HALF_UP 至最多 9 位小数，分母为零返回 null（Markdown 为 —）。独立舍入的占比之和可能略偏离 100%。
顶层包含 title、policy、disclaimer、warn_gt、critical_gt、n、m、chosen、candidates、workload、movement、alerts。
Markdown 在风险提示和候选标题中显示候选名，在广播与事务标题中显示 chosen，在查询明细中显示模式 id。
这些标识符均使用行内代码，保留大小写及所有下划线，区分 `tenant` 与 `_tenant_`。

- candidates[] 返回 name、routing、monotonic_writes、cardinality（不同 value 数）、rows、qps、shards。
  rows 和 qps 各含 total、gini、max_mean。含空片，按负载升序排列，i 从 1 开始，
  Gini = Σ((2i−n−1)×负载ᵢ)/(n×总量)，峰均比 = 最大负载×n/总量。
  shards[] 含 shard、rows、row_pct、qps、qps_pct，片号从 0 开始，占比按各自总量计算。
- workload.patterns[] 含 id、missing_key（布尔）、fanout、shard_qps。equal_keys 含 chosen 时扇出 1，否则扇出 n。
  workload 另含 query_qps、missing_qps、missing_pct（缺键 QPS 占查询 QPS）、shard_qps（Σ查询频率×扇出）、
  amplification（分片 QPS / 查询 QPS）、transaction_qps、two_pc_qps、two_pc_pct（2pc 占 local 与 2pc 之和）。
- movement 含所选键总量 keys、gb 和两种独立模拟 modulo、consistent。各含 moved_keys、moved_key_pct、moved_gb、moved_gb_pct。
  前者比较 hash % n 与 hash % m。后者从扩容环去掉 shard ≥ n 的节点还原旧环，取首个 token ≥ hash 的分片，越界回绕。
  归属变化时计一键并累加该键 GB，两项百分比分别按键数和容量计算。
- alerts[] 含 level、candidate、code。下表阈值均为拟议 / PENDING_POLICY_PARAM，按未舍入值判断。

|条件|level|code|
|---|---|---|
|峰均比 ≤ 2 或总量为零|无|无|
|2 < 峰均比 ≤ 5|WARN|ROWS_HOTSPOT 或 QPS_HOTSPOT|
|峰均比 > 5|CRITICAL|ROWS_HOTSPOT 或 QPS_HOTSPOT|
|range 且 monotonic_writes 为真|WARN|MONOTONIC_RANGE_WRITE|

本辅助工具不构成最终审计结论或上线批准。样本外键、索引裁剪、重试、事务协议额外消息、副本与迁移临时空间未计入。
迁移比较假设旧节点身份和原有环位置不变，不估算从范围分片直接切换到哈希的成本。

## 资源索引

- `engine.py` 离线计算与中英文标识的中文报告
- `test_engine.py` 边界、异常、文档示例与命令行测试
- `SKILL.md` 输入输出契约与规则
