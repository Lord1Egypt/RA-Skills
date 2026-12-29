---
name: vectordb-hnsw-ram-sizer
display_name: "向量数据库（HNSW / IVF-PQ）索引内存占用、量化压缩比、分片规划与 OOM 风险核算器"
version: "1.0.0"
description: "Compare vector index memory, storage, cost and capacity under proposed assumptions."
description_zh: "核算向量索引常驻与构建峰值，检查分片、副本和吞吐预算。"
---
# 向量索引容量规划

用于企业 RAG、语义搜索、多模态检索选型。所有默认值、容量阈值、时延与计费假设均为**拟议 / PENDING_POLICY_PARAM**。
仅作容量规划辅助工具，不构成最终审计结论或性能承诺。并发与时延须经压测验证。

## 使用示例

Python 3.10+，在技能目录运行。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--input 路径` 与 `--demo` 必选其一，路径 `-` 读标准输入。UTF-8，可带 BOM。
`--format json|md` 默认 json。帮助用 `-h` 或 `--help`。
无效输入或参数返回 1。有效报告默认返回 0，开启 `--strict-exit` 时任一方案 CRITICAL 返回 2，仅 WARNING 或正常仍为 0。
演示严格模式返回 2。下例严格模式返回 0。

```json
{
  "scenarios": [{
    "id": "search_A", "n": 1000000, "dim": 768, "m": 16,
    "pq_parts": 96, "nlist": 1024, "payload_bytes": 64,
    "node_gb": 8, "shards": 2, "replicas": 2,
    "target_qps": 500, "latency_ms": 40, "concurrency": 10,
    "price_per_gb": "2.50", "shard_bytes": 64000000
  }]
}
```

## 输入

根对象仅含 scenarios 数组（1 至 100 项）。拒绝重复键、多余字段和重复 id。
数值可用 JSON 数字或普通十进制字符串，最大 10^12，最多 9 位小数，不接受指数、前导加号、冗余前导零或布尔值。
允许为零的字段将负零归零。下表除标注可选外均必填。

|字段|含义及边界|
|---|---|
|id|区分大小写的唯一字符串，首位英文字母，其后限英文字母、数字、下划线、短横线，共 1 至 32 位|
|n, dim, m|向量总数、维数、HNSW M，正整数|
|pq_parts, nlist|PQ 子空间数、粗聚类中心数，正整数，前者整除 dim，后者 ≤ n|
|payload_bytes|每条过滤元数据及附加负担，非负整数字节|
|node_gb|单节点可用内存，正数，1 GB = 10^9 字节|
|shards, replicas|当前分片数、每片总副本数（含主本），正整数，shards ≤ n|
|target_qps, latency_ms|目标每秒查询数、单次查询时延预算（毫秒），正数|
|concurrency|每个分片副本可同时处理的查询数，正整数|
|price_per_gb|每 GB 每月内存单价（元），非负数|
|upper_factor|可选，含上层的图总倍率 ≥ 1，默认 1.1|
|headroom|可选，建索引或压实峰值倍率 ≥ 1，默认 1.5|
|shard_bytes|可选，每个分片副本固定常驻字节，非负整数，默认 0|
|max_multiple|可选，分片数相对最少片数的允许倍数 ≥ 1，默认 4|

## JSON 输出与核算

根字段 policy（拟议标记）、disclaimer（辅助声明）、scenarios（按输入顺序）。
每项有 id、parameters（除 id 外的输入及补齐的默认值）、plans（以下六种方案数组）。
所有数值按定点字符串输出，采用 Decimal 和 ROUND_HALF_UP。每个方案字段如下。

- method 为 Flat、HNSW-FP32、HNSW-FP16、HNSW-SQ8、HNSW-Binary、IVF-PQ 之一。
- vector_bytes 为单份全库向量字节，前五种每条依次为 4dim、4dim、2dim、dim、ceil(dim/8)，PQ 不保留原向量。
- graph_bytes 为单份全库图字节，仅 HNSW 按每片 ceil(片内条数 × m × 2 × 4 × upper_factor) 求和。
- code_bytes 为单份全库 PQ 编码 n × pq_parts（每段 8 位）。book_bytes_per_shard 为每片 FP32 粗中心和共享训练的 PQ 码本 (nlist + 256) × dim × 4。其余方案两项为 0。
- payload_bytes 为单份全库元数据总字节，即 n × 输入的 payload_bytes。
- disk_gb 为向量、图、编码、每片码本及元数据之和乘 replicas 后换算 GB。ram_gb 再加所有副本的固定常驻开销。
- peak_gb 汇总每个副本 ceil(常驻字节 × headroom) 并换算 GB。node_peak_gb 取其中最大值。
- compression 为同副本数的纯 FP32 向量字节除以集群常驻字节，保留 9 位，可小于 1。monthly_cost 为 peak_gb × 单价，保留 2 位。
- min_shards 按单节点可放条数 K 计算。先将节点字节除以 headroom 向下取整，扣每片码本与固定常驻，再除以每条字节（含未取整的图）向下取整。K ≤ 0 返回 null，否则为 ceil(n/K)。
- min_replicas = ceil(target_qps × latency_ms / (1000 × concurrency))。假设每次查询并行访问全部分片，在每片内均匀分流，单次占用一个并发位达预算时长。
- alerts 为含 level 和 code 的对象数组，正常为空。按当前配置检查，最少片数与副本数独立给出。

|code|触发条件|level|
|---|---|---|
|NODE_OOM|node_peak_gb > node_gb|CRITICAL|
|OVER_SHARDED|存在可行解且 shards > min_shards × max_multiple，提示碎片风险|CRITICAL|
|QPS_SHORTFALL|replicas < min_replicas|CRITICAL|
|SPARSE_LISTS|仅 IVF-PQ，floor(n/shards) < nlist|WARNING|

各项等于边界均不触发。均衡分片，片大小相差至多一条，每个分片副本独占一个节点。
模型不推断召回率、训练可行性、实际延迟或分配器碎片率。未单列日志、备份、原文、量化校准表及额外 ID，可在负担参数中预留。
不核算 GPU 显存或文档切块。

## 资源索引

- `engine.py` 提供离线计算、演示与中文报告。
- `test_engine.py` 提供边界与 CLI 回归测试。
