---
name: xinchuang-sla-hw-consistency
description: 政企信创系统高可用 SLA 与单机/集群硬件配置一致性冲突审计器。Audit availability, failover, capacity and CPU/OS/database architecture against a proposed hardware BOM.
version: "1.0.0"
---

# 政企信创系统高可用 SLA 与单机/集群硬件配置一致性冲突审计器

适用于售前复核、投标承诺审查和磋商答疑。例如单机承诺无感切换、裸盘容量被当作业务容量、纯内网服务要求公网 CDN、扩容资源未列入清单。每次审计一个部署域的一组目标，内外网独立系统请分别输入。可分别运行需求和承诺两套目标以复核同一 BOM。

## 使用

在仓库根目录用 Python 3.10+ 执行。仅用标准库，离线读取，报告写至标准输出。

```sh
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json
```

`--demo` 和 `--input` 必选其一。默认 Markdown。成功生成报告返回 0，启用 `--strict-exit` 后含 CRITICAL 返回 2，只有 WARNING 或全部 OK 仍返回 0。文件、参数、JSON 或结构错误写入标准错误流并返回 1。

## 输入 JSON

以下为拟议演练参数，均非实际业绩。顶层仅含 sla 和 bom 两个对象。所列字段均必填，不接受重复键或额外键。

```json
{
  "sla": {
    "availability_pct": "99.99", "downtime_min": 52,
    "rto_min": 30, "rpo_min": 5, "failover_s": 10,
    "app_failover": true, "db_ha": true,
    "peak_tps": 500, "peak_qps": 800, "headroom_pct": 20,
    "load_limit_pct": 70, "burst_factor": 2, "burst_min": 60,
    "usable_tb": 1000, "public_cdn": true
  },
  "bom": {
    "app_nodes": 1, "db_nodes": 1, "quorum": false,
    "downtime_min": 53, "rto_min": null, "rpo_min": 6, "failover_s": 12,
    "cores_per_node": 16, "ram_gb_per_node": 64,
    "cpu_demand": 18, "ram_gb_demand": 48,
    "tps_per_node": 500, "qps_per_node": 1000,
    "reserve_nodes": 0, "burst_min": 90,
    "disks": 6, "disk_tb": 4, "raid": "RAID5", "replicas": 1,
    "cpu_arch": "arm64", "os_arch": "arm64", "db_arch": "x86_64",
    "lan_only": true
  }
}
```

通常数值用非负十进制数或其字符串，建议普通十进制写法，整数部分最多 12 位、小数最多 8 位。计数仅收 JSON 整数，最多十亿。开关仅收布尔值。百分数按百分比点输入。时间和用量按同一验收范围填报。

|字段|类型与含义|
|---|---|
|sla.availability_pct、load_limit_pct|(0,100]，最低可用率、常规 CPU 与内存负载上限|
|两侧 downtime_min、rto_min、rpo_min、failover_s、burst_min|年停机分钟、恢复时间分钟、数据回退分钟、数据库切换秒、扩容分钟。sla 为上限，只有 failover_s 可填 null 表示不单列时限。bom 为方案能力，五项均可填 null 表示缺证|
|sla.app_failover、db_ha、public_cdn|开关，应用主备切换、数据库高可用、公网 CDN 要求|
|sla.peak_tps、peak_qps、headroom_pct|峰值事务及查询每秒速率、按需求额外增加的余量百分数|
|sla.burst_factor、usable_tb|扩至原规模的倍数 ≥1，业务可用 TB >0，按 1 PB = 1000 TB|
|bom.app_nodes、db_nodes、reserve_nodes|独立应用、数据库和额外可启动应用节点计数，前两者正数，预留可为零|
|bom.quorum、lan_only|开关，是否具备独立见证或有效仲裁、是否仅限内网|
|bom.cores_per_node、ram_gb_per_node|单应用节点物理核数为正计数，内存 GB 为正数|
|bom.cpu_demand、ram_gb_demand|应用池常规总需求，按核和 GB 计|
|bom.tps_per_node、qps_per_node|同负载模型的单应用节点吞吐能力，均 >0|
|bom.disks、disk_tb、raid、replicas|总盘数为正计数，单盘 TB >0，阵列枚举见下表，副本数为整数 1 或 3|
|bom.cpu_arch、os_arch、db_arch|处理器、系统与数据库目标指令集，均选 arm64、x86_64、loongarch64、riscv64、sw64、mips64、unknown|

## 规则与边界

PENDING_POLICY_PARAM / 拟议。以下审计模型及演练阈值待项目确认。使用 Decimal 比较原值，负载展示保留四位小数并用 ROUND_HALF_UP，采购数量向上取整。

|核验项|通过条件与异常处理|
|---|---|
|年停机|365 天按 525600 × (100 − 可用率) / 100 分钟折算，与明示年限额取小值。99.9%、99.95%、99.99% 各为 525.6、262.8、52.56 分钟|
|应用与数据库|有效年限额 ≤262.8 分钟时两层均需至少 2 个独立节点。应用切换单独触发应用双节点。db_ha 或非空切换目标单独触发数据库双节点。数据库高可用另需仲裁|
|时限|方案值 ≤ 目标通过，超过为 CRITICAL，缺证为 WARNING。未约定切换时限或倍数为 1 时跳过对应时限|
|负载|各需求 ≤ 节点数 × 单机容量 × 负载上限 / 100。超过物理总量另标超分|
|吞吐|TPS、QPS 分别要求节点数 × 单机能力 ≥ 峰值 × (1 + 余量 / 100)|
|扩容|基线 B 取现有应用数和上述各应用约束所需台数的最大值，预留 ≥ ceil(B × 倍数) − B。补配基线和预留分别计数|
|架构与网络|已知指令集冲突、纯内网同时要求公网 CDN 均为 CRITICAL。unknown 另报 WARNING|
|存储|各副本独占等宽盘组，组宽 N = 总盘数 / 副本数。可用量为下表数据盘数 × 单盘 TB，等于需求通过。补齐每组最小合法盘数后汇总新增盘数|

|阵列|合法 N|每组数据盘数|
|---|---|---|
|NONE|≥1|N|
|RAID1|≥2 且偶数，按镜像对汇总|N / 2|
|RAID5|≥3|N − 1|
|RAID6|≥4|N − 2|
|RAID10|≥4 且偶数|N / 2|

无法均分或非法盘组按输入错误处理。除表中另列情况外，违反约束为 CRITICAL。所有缺口只计算非负增量。

## 输出 JSON 与限制

- skill_id、version、policy 为字符串。overall_severity 取 CRITICAL、WARNING、OK 中最严重一级。summary 按这三个键给出整数计数。
- metrics 含 availability_pct、annual_budget_min、annual_limit_min、raw_tb、usable_tb，均为十进制字符串。
- checks 为对象数组，每项含字符串 code、severity、detail、question。通过项的 question 为空，其余可用于澄清函。
- minimum_bom_delta 含非负整数 app_nodes、db_nodes、quorum_mechanisms、disks、reserve_nodes。仲裁以机制套数计，未推定必须购买实体设备。

补配下限假设应用节点同型、正常运行时线性扩展、数据库独立部署、磁盘同规格且允许重组。未扣格式化、热备和元数据损耗，未验证副本故障域、机箱槽位、故障后剩余吞吐或扩容自动化。年停机按输入方案值核对，不从单次 RTO 推算年故障频次。时限、软件版本认证、混合负载、响应分位数与网络隔离仍需独立核验。
