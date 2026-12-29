---
name: datalake-smallfile-scan-opt
display_name: "数据湖（Parquet / Iceberg / Delta）小文件合并（Compaction）与分区剪枝扫描成本审计器"
version: "1.0.0"
description: "Audit partition file sizes, pruning, scan charges, compaction payback and vacuum candidates offline."
description_zh: "按单表活动清单和月查询负载核算小文件比例、扫描差额、合并收益和过期对象容量。"
---
# 使用示例

在技能目录运行，需 Python 3.10+，仅用标准库。适用于查询变慢排查、合并预算与清理前复核。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必选且二选一 `--demo` 或 `--input <path.json>`。可选 `--format json|md`（默认 json）、`--strict-exit`，帮助用 `-h` 或 `--help`。
正常或仅 WARNING 返回 0，CRITICAL 仅在严格模式返回 2（演示含严重告警），参数或输入错误返回 1，错误写入 stderr。

以下 input.json 返回 0，目标 1 个文件，月节省 3.00 USD，回本 2 个月。

```json
{
  "scan_usd_per_tb": "5",
  "compaction_usd": "6",
  "target_mb": 256,
  "partitions": [
    {"id":"pA","files":[{"id":"a","bytes":80000000},{"id":"b","bytes":120000000}]}
  ],
  "queries": [
    {"id":"qA","scanned_bytes":160000000,"returned_bytes":40000000,
     "partitions_read":1,"filter_hit":false,"monthly_runs":6000,"projected_bytes":60000000}
  ],
  "inactive_files": [
    {"id":"c","bytes":9000000,"kind":"orphan","expired":true,"vacuumed":false}
  ]
}
```

## 输入约束

UTF-8 JSON 对象，允许 BOM，拒绝重复键和未列出的字段。键名和字符串值禁止包含 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括转义后解码出的控制字符。除下列可选项外均必填。
数值用普通十进制 JSON 数或字符串，两者均拒绝科学计数法（e/E）和布尔值。整数部分为 1 至 24 位数字，可选小数部分为 1 至 6 位数字。数值非负且小于 10²⁴，允许负零。除单价与成本外须为整数值。
id 匹配 `[A-Za-z][A-Za-z0-9_-]{0,47}`，排除 NaN、Inf、Infinity（忽略大小写）。分区、查询各自唯一，活动及非活动文件共用唯一标识空间。仅用脱敏代号。

- scan_usd_per_tb 为 USD/TB，compaction_usd 为一次性合并成本 USD。可选 target_mb 默认 256。
- partitions 非空数组，每项含 id 和非空 files 数组，文件含 id、正数 bytes。
- queries 非空数组，每项含 id、正数 monthly_runs、布尔 filter_hit（分区过滤实际剪除至少一个分区）、partitions_read（实际读取分区数），以及单次 returned_bytes ≤ projected_bytes ≤ scanned_bytes（返回、拟议优化后扫描、实际扫描）。
- 读取 k 个分区时 k 不超过分区总数，扫描量在 k 字节至最大的 k 个分区容量之和之间。读遍所有分区时 filter_hit 只能为 false。读少量分区也可能由其他机制引起。
- 可选 inactive_files 默认空数组。每项含 id、正数 bytes、kind（snapshot 或 orphan）、布尔 expired（已越过保留期）和 vacuumed（已清理）。只报无活动引用的独立物理文件。

## 规则与边界

所有阈值、目标与收益假设均为拟议 / PENDING_POLICY_PARAM。MB = 10⁶ B，TB = 10¹² B。

|条件|处理|
|---|---|
|target_mb 在 [128,256] 内|按分区取文件数与总字节除目标字节向上取整的较小值，区间外拒绝|
|文件 < 16 MB|计小文件，等于或超过不计|
|小文件数 / 文件数 > 70%|分区和全表分别触发 CRITICAL SMALL_FILE_BLOAT，按原始计数判断|
|占比 ≤ 70% 且实际数 > 目标数|WARNING EXCESS_OPENS，否则无文件告警|
|扫描量等于全表活动字节|CRITICAL FULL_SCAN，读遍分区但扫描量较小不触发|
|expired 为真且 vacuumed 为假|按类型累计候选字节，其余排除|

全表目标取分区目标之和。打开倍数 = 实际数 / 目标数，假设每文件一次打开，作为元数据开销代理。
扫描费用 = 扫描字节 / TB × 单价。差额费用按扫描减返回计。月合计与命中率按 monthly_runs 加权。
月节省按实际减预计扫描量计费，首月净收益 = 月节省 − 合并成本，首月 ROI = 净收益 / 成本，回本月数 = 成本 / 月节省。

## JSON 输出

数值均为定点字符串，金额 2 位、单价和比率 6 位，百分数已乘 100。先汇总再 ROUND_HALF_UP，零分母返回 null（Markdown 为 —）。

- 顶层 title、disclaimer、policy 为文本，target_mb、small_lt_mb、critical_gt_pct、scan_usd_per_tb 为策略和价格。
- table 对象（id 为 *）与 partitions 数组元素均含 id、files、bytes、small_files、small_pct、target_files、open_factor。
- queries 数组保留输入各字段，增加布尔 full_scan 和单次 waste_bytes、waste_pct（差额占扫描量）、scan_usd、waste_usd。
- monthly 对象含 runs、filter_hit_pct、scanned_bytes、returned_bytes、projected_bytes、scan_usd、waste_usd、full_scan_waste_usd（全扫差额子集）、savings_usd。
- roi 对象含 compaction_usd、first_month_net_usd、first_month_roi_pct、payback_months。
- vacuum 对象含 snapshot_bytes、orphan_bytes、reclaimable_bytes。
- alerts 数组元素含 level、code（见边界表）、scope（分区或查询 id，全表为 *）、message 中文说明。

仅为辅助测算工具，不构成最终审计结论或删除授权。单表单次读取、同口径字节模型，不适用重复扫描或结果膨胀。合并本身不保证减少扫描量，无依据时预计量填实际量。过期状态由上游核验，不解析原始表格式、不执行清理。

## 资源索引

- `engine.py` 离线 CLI 与脱敏演示
- `test_engine.py` 边界、冲突和 CLI 测试
