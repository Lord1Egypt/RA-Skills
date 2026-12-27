---
name: etl-recon-balance-checker
display_name: 跨库迁移与日终 ETL 对账引擎（总行数/金额校验和/主键差集/空值率漂移确定性核验）
version: "1.0.0"
description: Reconcile offline migration or daily ETL snapshots using exact decimal totals, null-rate drift and primary-key differences.
description_zh: 对单表脱敏汇总或完整行快照执行离线核验，生成净差额和对账凭证摘要。
examples_zh:
  - 核验迁移前后金额合计及空值率漂移
  - 定位日终装载漏行、多行、重复主键和字段差异
---

# 跨库迁移与日终 ETL 对账引擎

仅供辅助核验，结果不构成最终审计结论或正式认证。每次处理一对同口径快照。先确认截止时点、过滤条件、币种和单位一致。仅提供脱敏数据，差异中会保留主键及字段原值。

## 调用

在技能目录使用 Python 3.10+，仅依赖标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

`--demo` 与 `--input 路径` 必选其一，路径为 `-` 时读取标准输入。接受 UTF-8 JSON，可带 BOM。`--format json|md` 默认 json。`-h` 或 `--help` 查看帮助。成功默认退出 0，启用 `--strict-exit` 后存在 CRITICAL 退出 2，只有 WARNING 或无告警仍为 0。参数、读取或输入错误向 stderr 输出错误并退出 1。演示含四类逐行差异，严格模式退出 2。

## 输入

根对象必填 mode、source、target。拒绝重复 JSON 字段及未定义的配置项。列名和文本主键须为非空可打印字符串，无首尾空白。十进制数可用 JSON 数字或十进制字符串（可选负号、整数、可选小数点及小数），整数部分最多 38 位，小数最多 18 位，拒绝布尔值及非有限数。使用 Decimal，精度 80，ROUND_HALF_UP，比较前不舍入。合计允许负数。

### summary 汇总

两侧各必填 row_count、distinct_key_count（非负 JSON 整数，去重数不超过行数，仅空表为零）、sums（列名到合计）、null_rates（列名到空值率）。两个映射可为空，各自的列集合须跨侧一致。空表合计及空值率约定为零，全空列合计为零。根级可选 null_rate_tolerance，默认 0。空值率及容差均为 [0,1] 比例。所有容差均为**拟议 / PENDING_POLICY_PARAM**。

```json
{
  "mode": "summary",
  "null_rate_tolerance": "0.01",
  "source": {"row_count": 100, "distinct_key_count": 100, "sums": {"amount": "80.20"}, "null_rates": {"note": "0.02"}},
  "target": {"row_count": 100, "distinct_key_count": 100, "sums": {"amount": "80.2"}, "null_rates": {"note": "0.03"}}
}
```

结果为 BALANCED，净额为 "0"，漂移等于容差，1 条 WARNING。

### records 逐行

两侧均为行对象数组，可为空。根级必填 primary_key（单列名），可选 sum_columns（不重复列名数组，默认空，不含主键）。每行须有主键及全部求和列。主键可为文本或 JSON 整数，两种类型严格区分。求和列允许 null（合计按零，但逐值区分 null 与零），其余字段仅接受文本、JSON 数字或 null。普通文本按原文比较，求和列的数字字符串转为数值。缺字段与显式 null 有别。

```json
{
  "mode": "records",
  "primary_key": "id",
  "sum_columns": ["amount"],
  "source": [{"id": "A", "amount": "8.10"}, {"id": "B", "amount": 2}],
  "target": [{"id": "B", "amount": 2}, {"id": "A", "amount": "8.09"}]
}
```

结果为 UNBALANCED，amount 净差额 "-0.01"，A 的源下标 0、目标下标 1。

## 判定边界

|条件|结果|
|---|---|
|任一指标净差为零|该指标 OK|
|绝对空值率漂移大于零且小于或等于容差|WARNING|
|绝对空值率漂移大于容差|CRITICAL|
|行数、去重数或任一列合计净差非零|CRITICAL|
|任一侧去重数小于行数，或逐行存在任一类差异|CRITICAL|

逐行模式按全部行（含重复行）重算行数、去重数与指定合计，仅对两侧各出现一次的键逐字段配对。汇总模式信任传入的空值率和合计，无法证明逐行一致。逐行模式不计算空值率漂移。引擎在内存中处理快照，不连接数据库，不解析 SQL、时间窗口或业务文本。

## JSON 输出

- mode 回显模式，policy 为“拟议 / PENDING_POLICY_PARAM”，disclaimer 为辅助核验声明。primary_key 在汇总模式为 null，null_rate_tolerance 在逐行模式为 null。
- status 有 CRITICAL 为 UNBALANCED，否则为 BALANCED。net_discrepancy 包含 row_count、distinct_key_count、sums（逐列映射），一律目标减源。计量值与容差输出为普通十进制字符串，去尾零、负零归零。
- checks 数组各项包含 metric（row_count、distinct_key_count、sum、null_rate）、column（非列指标为 null）、source、target、delta（目标减源）、level（OK、WARNING、CRITICAL）。
- differences 含四个数组，汇总模式全部为空。missing_in_target 和 extra_in_target 项含 key、indices（分别为源、目标下标数组），duplicate_keys 项另含 side（source 或 target）。field_mismatches 项含 key、source_index、target_index、field、source、target，后两者是 [类型,值]，类型为 number（十进制字符串）、text（原文）、null 或 absent（后二者值为 JSON null）。主键保留原类型，下标从 0 起。
- alerts 数组各项含 level、code、field。非 OK 指标按项告警，code 为 metric，field 为 column。汇总重复键按侧告警，code 为 duplicate_keys，field 为侧名。逐行按非空差异数组各告警一次，code 为数组名，field 为 null。
- certificate 含 critical、warnings（对应告警条数）、difference_counts（四个差异数组名到数组长度）。条数及下标为 JSON 整数。Markdown 提供中文汇总及告警定位。
