---
name: embed-model-migration-calc
display_name: "向量库 Embedding 模型升级重算（Re-Indexing）成本、双写存储峰值与切换停机窗口测算器"
version: "1.0.0"
description: "Compare API, batch and GPU backfill costs, peak index capacity and rollback readiness."
description_zh: "比较三种重算方案的费用与限速耗时，预审双写峰值、停写时间及回滚条件。"
---
# 使用示例

适用于更换嵌入模型、影子索引回填及上线前容量评审。仅作规划辅助工具，不构成最终审计或零停机保证。
所有时间预算及预留阈值均为拟议 / PENDING_POLICY_PARAM，示例单价仅用于演算。

在仓库根目录运行，Python 3.10+，仅使用标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径必须二选一。--format 可选 json（默认）或 md。-h / --help 显示帮助。
输入或参数无效返回 1。有效报告默认返回 0，加 --strict-exit 后有 CRITICAL 返回 2，其余返回 0。
演示首条命令返回 2。下方输入选择 batch，回填 1 小时，费用 0.072 美元，停写 4 秒，返回 0。

```json
{
  "corpus": [{"id":"组甲","chunks":2400,"tokens_per_chunk":500}],
  "chunks_per_request":10,
  "method":"batch",
  "window_hours":1,
  "api":{"rpm":10,"tpm":20000,"usd_per_million":"0.12"},
  "batch":{"rpm":5,"tpm":20000,"usd_per_million":"0.06"},
  "gpu":{"devices":2,"tokens_per_second_per_device":5000,"usd_per_device_hour":"1.5"},
  "old":{"kind":"HNSW","dimensions":768,"bytes_per_component":4,"copies":2,"ram_extra_bytes":256,"disk_extra_bytes":320},
  "new":{"kind":"IVF","dimensions":1536,"bytes_per_component":4,"copies":2,"ram_extra_bytes":64,"disk_extra_bytes":128},
  "cluster":{"ram_gib":1,"disk_gib":1,"headroom_pct":10,"ram_usd_per_gib_month":5,"disk_usd_per_gib_month":"0.1"},
  "cutover":{"pending_per_hour":60,"sync_per_second":20,"switch_seconds":1,"max_seconds":4,"keep_old_live":true}
}
```

## 输入约束与算法

UTF-8 JSON 对象，可带 BOM。示例各层字段全部必填，拒绝重复键或多余字段。
数值接受普通十进制 JSON 数或同形字符串，整数部分最多 18 位，小数最多 12 位。
不接受科学计数、前导加号、多余前导零、布尔数或负值。负零归零，整数允许全零小数部分。

|字段|约束和单位|
|---|---|
|corpus|1 至 10000 组。id 为唯一可打印字符串，1 至 128 字符，无首尾空白。chunks 块数、tokens_per_chunk 每块 token 数均为正整数|
|chunks_per_request|每请求块数上限，正整数。每组单独向上取整再求和|
|method / window_hours|api、batch、gpu 三选一。所选回填窗口为正数，单位小时|
|api / batch|rpm 每分钟请求数、tpm 每分钟 token 数均为正整数，usd_per_million 为每百万 token 美元单价|
|gpu|devices 正整数卡数，tokens_per_second_per_device 单卡有效吞吐为正数，usd_per_device_hour 为单卡小时美元单价|
|old / new|kind 为 HNSW 或 IVF。dimensions 维数、bytes_per_component 分量字节数、copies 含主副本总份数均为正整数。ram_extra_bytes、disk_extra_bytes 为每块每份额外内存、磁盘字节，按对应索引实测或预算填写|
|cluster|ram_gib、disk_gib 为正数，表示可分配给两个索引的容量。headroom_pct 在 [0,100) 内。ram_usd_per_gib_month、disk_usd_per_gib_month 为每 GiB 每月美元单价|
|cutover|pending_per_hour 每小时净积压更新块数，sync_per_second 停写后每秒同步块数须为正，switch_seconds 固定切换秒数，max_seconds 停写预算秒数。keep_old_live 为切换后是否保留并持续更新旧索引的布尔值|

总块数为各组块数之和，总 token 为各组块数乘每块 token 后求和。
两类 API 均按 max(请求数/RPM, token 数/TPM) 除以 60 得小时，费用按总 token 计。
GPU 小时为总 token 除以（卡数 × 单卡吞吐 × 3600），费用为小时 × 卡数 × 单卡时价。
按连续平均限速及线性并行估算，假定单次请求可受理，不含排队、冷启动、重试和建库写入瓶颈。

每侧每种资源字节为总块数 × 总份数 ×（维数 × 分量字节数 + 对应额外字节）。
按完整向量同时驻内存和落盘测算，图边、倒排表、元数据等通过额外字节计入。
峰值为两侧相加。各侧月费为内存、磁盘分别除以 1073741824 后乘对应月单价再求和。
仅比较索引资源月费，不含在线推理、临时构建空间和其它业务占用。

按已有块更新、总块数不变估算。增量为所选未舍入小时 × 每小时净积压，向上取整。
停写后追平增量再切换，总停写秒数为增量除以同步速度再加固定切换秒数。
持续双写无积压可填 0。净新增块须另做容量预算。回滚仅核查旧索引保留声明，不验证数据一致性。

## 风险边界

|比较项|小于|等于|大于|
|---|---|---|---|
|所选小时与窗口|通过|通过|CRITICAL BACKFILL_WINDOW|
|停写秒数与预算|通过|通过|CRITICAL DOWNTIME|
|峰值与物理容量|检查预留|CRITICAL|CRITICAL|
|未耗尽时峰值与容量 × (1 − 预留百分比/100)|通过|通过|WARNING|

容量耗尽代码为 RAM_EXHAUSTED、DISK_EXHAUSTED，预留不足为 RAM_RESERVE、DISK_RESERVE。
keep_old_live 为 false 触发 CRITICAL ROLLBACK。仅所选方案参与时间判定。

## JSON 输出

所有数值为无指数十进制字符串，最多 12 位小数，ROUND_HALF_UP 后去尾零。比较使用未舍入值。

|路径|内容|
|---|---|
|顶层|title、policy、disclaimer 文本，method、window_hours、headroom_pct，chunks、tokens、requests 总量|
|plans 下 api、batch、gpu|hours、usd、bottleneck（RPM、TPM、RPM+TPM 或 GPU）|
|old、new|kind、dimensions、ram_bytes、disk_bytes、monthly_usd|
|monthly_delta_usd|新月费减旧月费，负值为节省|
|peak 下 ram、disk|used_bytes 双写合计、capacity_bytes 物理容量、safe_bytes 预留后上限|
|cutover|delta_chunks、sync_seconds、switch_seconds、downtime_seconds、max_seconds 及布尔 keep_old_live|
|alerts|数组，每项含 level、code、message，无风险为空数组|

## 资源索引

- engine.py 提供 CLI、内置演示和两种报告。
- test_engine.py 提供边界、异常输入、文档示例及命令行回归测试。
