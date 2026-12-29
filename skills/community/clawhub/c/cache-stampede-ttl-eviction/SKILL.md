---
name: cache-stampede-ttl-eviction
display_name: "分布式缓存雪崩（Stampede）、TTL 抖动防同步过期与淘汰抖动内存碎片审计器"
version: "1.0.0"
description: "Audit synchronized expiry, hot misses, eviction pressure, fragmentation and oversized keys offline."
description_zh: "合并剩余 TTL 直方图和批量预热计划，检查并发回源、淘汰压力、内存碎片与大键。"
---
# 缓存过期与内存风险审计

适用于预热发布前、命中率下滑或淘汰突增时的离线排查。仅需 Python 3.10+ 标准库。
本工具仅作辅助分析，不构成最终审计结论。所有默认及覆盖阈值和建议均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录运行。将下方 JSON 保存为 UTF-8 的 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必须二选一 `--demo` 或 `--input <path.json>`。`--format json|md` 默认 md。
有效输入默认退出 0。加 `--strict-exit` 时任一 CRITICAL 退出 2，无风险或仅 WARN 退出 0。
参数或输入无效时退出 1，错误写入标准错误流。`--help` 查看帮助。

```json
{
  "metrics": {"hits": 90, "misses": 10, "evicted_per_sec": 2, "expired_per_sec": 1, "mem_fragmentation_ratio": "1.5"},
  "ttl_histogram": [{"id": "pool", "ttl_sec": 120, "count": 600, "jittered": false}],
  "warm_batches": [{"id": "warm", "warm_sec": 20, "ttl_sec": 110, "count": 400, "jittered": false}],
  "keys": [{"id": "item", "qps": 8, "db_rebuild_sec": "0.25", "singleflight": false, "mutex": false, "bytes": 2049, "elements": 0}],
  "policy": {"byte_cap": 1024}
}
```

示例严格模式退出 2。桶 [120,180) 未抖动键共 1000 个，建议随机增加 0 至 119 秒。
item 放大因子为 2，建议拆为 3 片。另有淘汰压力预警。

## 输入 JSON

根对象除 policy 可省略外，字段及各行字段均按示例完整提供。拒绝多余字段、重复字段及未知策略。
数值用普通十进制 JSON 数字或字符串，范围 0 至 999999999999999999，整数部分最多 18 位，小数最多 6 位。
不接受指数、非有限值或布尔数字。负零按零处理。布尔字段仅接受 true 或 false。
三个数组各允许 0 至 10000 行。id 为全局唯一、区分大小写的脱敏代号，以英文字母开头，
后接至多 47 个英文字母、数字、下划线或短横线，保留字 NaN、Inf、Infinity 不区分大小写。

|字段|含义与约束|
|---|---|
|metrics|同一观测窗的 hits、misses 为非负整数，evicted_per_sec、expired_per_sec 为非负速率，mem_fragmentation_ratio 为正数|
|ttl_histogram[]|id、剩余整秒 ttl_sec（正整数，非递减）、键数 count（正整数）、是否已施加独立随机延时 jittered（布尔）|
|warm_batches[]|同上，ttl_sec 为写入时的正整数寿命，另有距快照的非负整数秒 warm_sec，仅按 warm_sec 非递减排列|
|keys[]|id、每秒请求 qps、重建秒数 db_rebuild_sec、请求合并 singleflight 和互斥 mutex 两个布尔值、正整数 bytes、非负整数 elements（标量填 0）|
|policy|可选对象，可单独覆盖下表任意阈值，均须为正数|

## 判定与边界

以下规则均为拟议 / PENDING_POLICY_PARAM。时间以快照为零点，固定 60 秒左闭右开桶。
存量按 ttl_sec，预热按 warm_sec + ttl_sec 入桶。两组应为互不重复的键群。

|策略字段|默认|触发条件及告警码|
|---|---:|---|
|cliff_keys|1000|整数 > 1，桶内 jittered=false 的键数 ≥ 阈值触发 CRITICAL TTL_CLIFF|
|amplification|2|阈值 > 1，qps × db_rebuild_sec ≥ 阈值且两项保护均关闭触发 CRITICAL HOT_MISS|
|hit_floor|0.9|阈值 ≤ 1，hits / (hits + misses) 低于阈值触发 WARN LOW_HIT，无请求跳过|
|eviction_limit|1|淘汰速率 > 阈值 × 过期速率触发 WARN EVICTION_THRASH，两者均零不触发|
|frag_floor|1|碎片率严格低于下限触发 CRITICAL SWAP_RISK，下限须小于上限|
|frag_ceiling|1.5|碎片率严格高于上限触发 WARN FRAGMENTATION|
|byte_cap|1048576|整数，字节数超限触发 WARN BIG_KEY|
|element_cap|10000|整数，元素数超限触发 WARN BIG_KEY，同键合并一次|

对触发的桶，令 N 为未抖动键数，建议每键独立均匀增加 0 至 60 × ⌈N / (cliff_keys − 1)⌉ − 1 整秒（含两端）。
按期望负载估算，需校验业务新鲜度、相邻桶叠加和随机波动。已抖动记录计入总量，保护有效性依赖输入。
建议分片数取 1、⌈bytes / byte_cap⌉、⌈elements / element_cap⌉ 的最大值，假设可以均分，需复核单元素大小及额外开销。
回源并发量为估算值。碎片率单项无法证实换页，需对照系统指标。本工具不连接缓存、不执行拆分或容量规划。

## 输出 JSON

所有数值为普通十进制字符串。命中率和淘汰过期比按 ROUND_HALF_UP 最多保留六位小数，分母为零返回 null。
判定使用未舍入值。Markdown 展示同一组判定。

|字段|类型和内容|
|---|---|
|policy、disclaimer|字符串，分别为策略标签和辅助工具声明|
|thresholds|对象，含上表全部生效策略字段|
|metrics|输入指标对象加 hit_ratio、eviction_ratio（淘汰速率除以过期速率）|
|buckets[]|start_sec、end_exclusive_sec、来源代号字符串数组 ids、总量 total、未抖动量 unjittered、建议增加上限 jitter_max_sec（未触发为 null）|
|keys[]|字符串 id、amplification、布尔 protected（任一保护）、bytes、elements、shards|
|alerts[]|字符串 level（WARN 或 CRITICAL）、code、target（metrics、桶起始秒或键代号）、message，无告警为空数组|

## 资源索引

- `engine.py` 提供离线 CLI、脱敏演示和报告渲染。
- `test_engine.py` 覆盖策略边界、输入校验、示例与 CLI 退出码。
- `SKILL.md` 提供字段、规则和使用示例。
