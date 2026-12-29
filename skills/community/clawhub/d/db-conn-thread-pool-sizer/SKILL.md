---
name: db-conn-thread-pool-sizer
display_name: "数据库连接池与服务线程池容量核算器（利特尔法则/锁争用/多实例连接上限校核）"
version: "1.0.0"
description: "Estimate worker and connection demand and check shared database budgets, memory and timeouts."
description_zh: "用分位延迟估算单副本池需求，汇总共享节点连接与内存预算，校核超时顺序。"
---
# 数据库连接池与服务线程池容量核算器（利特尔法则/锁争用/多实例连接上限校核）

适用于扩副本、调整连接池、排查锁等待或请求超时。每次只核算一个数据库节点，主库和只读副本分别输入。
所有策略与经验阈值均为 **拟议 / PENDING_POLICY_PARAM**。本工具仅辅助估算，非最终审计结论。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为工作目录下的 `input.json`。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format md|json` 默认 md。
成功默认退出 0，指定 `--strict-exit` 且出现 CRITICAL 时退出 2，只有 WARNING 或无告警仍为 0。
参数或输入错误退出 1，错误写入标准错误，不生成报告。上述命令依次退出 0、2、0。

```json
{
  "database": {
    "db_max_connections": 100, "core_count": 8, "effective_spindle_count": 1,
    "admin": 4, "migration": 2, "monitoring": 2,
    "db_wait_timeout_ms": 600000, "per_conn_mb": 12, "available_ram_mb": 512
  },
  "services": [
    {
      "id": "read", "replicas": 2, "max_pool_size": 8, "min_idle": 2,
      "peak_qps": 100, "p95_ms": 20, "p99_ms": 45,
      "cpu_count": 4, "wait_ms": 15, "compute_ms": 5,
      "connection_timeout_ms": 500, "request_timeout_ms": 2000, "max_lifetime_ms": 540000
    }
  ]
}
```

示例无告警。每副本 L95 为 2、L99 为 4.5，P99 需 5 个连接，工作线程估算为 16。
含预留共 24 个连接，安全余量 56，满池含预留占 288 MB。

## JSON 输入

UTF-8 对象（可带 BOM），仅含 database 对象和 services 数组（1 至 1000 项）。除 safe_cap 外均必填，拒绝未知键和重复键。
命令行参数、JSON 键名和字符串值均禁止 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），
包括 JSON 转义解码后的控制字符。字符串外允许 JSON 规定的空白。

数值可用 JSON 数字或十进制字符串，两者格式要求相同。仅允许 ASCII 数字，可带负号，整数部分 1 至 13 位，
除单个 `0` 外禁止前导零（如 `"0000000000100"`）。拒绝科学计数法（含 `e` 或 `E`）、正号、字符串内空白、布尔和非有限数。
表中整数须不带小数点（如 `2`、`"2"` 有效，`2.0`、`"2.0"` 无效）。其他数值可带 1 至 6 位小数，末尾零计入位数。
数值最大为 10^12，默认须为正。允许零的字段按上述格式接受负零并归零。时间均为毫秒，内存为 MB。

|对象|字段|含义|
|---|---|---|
|database|db_max_connections, core_count, effective_spindle_count|节点连接硬上限、数据库核心数、有效磁盘轴数，均为整数，轴数可为零|
|database|admin, migration, monitoring|管理、迁移、监控预留连接数，非负整数，每节点仅计一次|
|database|safe_cap|可选安全比例，(0,1]，默认 0.8，拟议 / PENDING_POLICY_PARAM|
|database|db_wait_timeout_ms, per_conn_mb, available_ram_mb|空闲断连时间、单连接内存、连接可用内存|
|services[]|id|区分大小写且唯一，完整匹配 `[A-Za-z][A-Za-z0-9_-]{0,47}`，仅用脱敏代号|
|services[]|replicas, max_pool_size, min_idle|副本数、每副本连接上限和最小空闲数，均为整数，最小空闲可为零且不超过上限|
|services[]|peak_qps, p95_ms, p99_ms|单副本峰值数据库查询次数/秒（可为零），查询延迟 P95 ≤ P99|
|services[]|cpu_count, wait_ms, compute_ms|单副本核心数（整数）、每任务 I/O 等待（可为零）、CPU 计算时间|
|services[]|connection_timeout_ms, request_timeout_ms, max_lifetime_ms|获取连接、请求超时与最大连接寿命|

## JSON 输出与边界

顶层 title、policy、disclaimer 为标题、策略标记与免责声明字符串，另有 summary 对象、services 和 alerts 数组。
数值均为普通十进制字符串。Decimal 运算精度 80，ROUND_HALF_UP，容量取整使用向上取整。
Markdown 展示共享节点预算、单副本估算表与风险提示。

- services[] 按输入顺序保留 id、replicas、max_pool_size、min_idle。
  l95、l99 = peak_qps × 对应延迟 / 1000，pool95、pool99 为各自向上取整值。
  worker_threads = 向上取整(cpu_count × (1 + wait_ms / compute_ms))，适用于 HTTP 或工作线程。
  connections = replicas × max_pool_size。
- summary 保留 db_max_connections、实际 safe_cap、available_ram_mb。
  safe_limit = db_max_connections × safe_cap，reserved 为三类预留之和，pooled 为 connections 之和，
  total = pooled + reserved，headroom = safe_limit − total。
  hikari = 2 × core_count + effective_spindle_count，aggregate_l99 为各服务 replicas × l99 之和。
  idle_connections 为各服务 replicas × min_idle 之和，idle_mb、peak_mb 分别为 idle_connections、total 乘 per_conn_mb。
- alerts[] 每项含 level、code、service_id（节点级为 null）、message（中文提示）。无风险时为空数组。

|code|触发条件|level|
|---|---|---|
|CONNECTION_STORM|total > safe_limit|CRITICAL|
|REQUEST_TIMEOUT|connection_timeout_ms ≥ request_timeout_ms|CRITICAL|
|LIFETIME|max_lifetime_ms ≥ db_wait_timeout_ms|CRITICAL|
|POOL_SHORT|max_pool_size < l99|WARNING|
|LOCK_PRESSURE|aggregate_l99 > hikari|WARNING|
|POOL_LARGE|pooled > hikari|WARNING|
|IDLE_RAM|idle_mb > available_ram_mb|WARNING|
|PEAK_RAM|peak_mb > available_ram_mb|WARNING|

各项独立判断。利特尔法则使用长期均值，此处分位延迟仅构造压力情景，假定同服务各副本同时达峰、查询期间独占连接。
经验值用于提示潜在争用，无法证明死锁或泄漏。上线前结合实际持有时长、事务、锁等待和内存压测复核。

## 资源索引

- `engine.py` 提供离线 CLI 与脱敏演示。
- `test_engine.py` 提供边界、示例和 CLI 回归测试。
