---
name: db-index-bloat-redundancy
display_name: "数据库冗余索引、前缀被覆盖索引、表/索引膨胀率（Bloat）与写入放大成本审计器"
version: "1.0.0"
description: "Audit B-tree duplicates, left prefixes, unused indexes, storage bloat and modeled logical writes offline."
description_zh: "按表核对有序索引键与过滤条件，估算膨胀、逻辑写入和可释放空间。"
---
# 使用示例

适用于索引清理评审、写入成本排查和空间维护前复核。仅为辅助工具，非最终审计结论。
在仓库根目录用 Python 3.10+ 运行。将下例保存为 UTF-8 的 `snapshot.json`。

```json
{
  "start": "2026-01-01T00:00:00Z",
  "end": "2026-02-01T00:00:00Z",
  "tables": [{
    "id": "events", "inserts": 9000, "updates": 800, "deletes": 200,
    "actual_bytes": 1000000000, "ideal_bytes": 700000000,
    "indexes": [
      {"id": "short_key", "columns": ["k"], "unique": false, "constraint": false,
       "idx_scan": 0, "actual_bytes": 500000000, "ideal_bytes": 250000000,
       "resident_bytes": 80000000},
      {"id": "long_key", "columns": ["k", "ts"], "unique": false, "constraint": false,
       "idx_scan": 90, "actual_bytes": 600000000, "ideal_bytes": 600000000,
       "resident_bytes": 90000000, "predicate": ""}
    ]
  }]
}
```

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input snapshot.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 二选一，`--format json|md` 默认 md，`-h/--help` 查看帮助。
输入或参数错误退出 1。成功退出 0，启用 `--strict-exit` 且有 CRITICAL 时退出 2。
演示含严重风险。文件示例为 WARN，触发 BLOAT、LEFT_PREFIX、UNUSED，退出 0。
逻辑放大由 3 倍降至预计 2 倍，候选磁盘 0.5 GB、缓冲池 0.08 GB。

## 输入契约

只接受以下字段，除 predicate 外均必填。禁止重复 JSON 键。

|层级|字段与类型|
|---|---|
|根对象|start、end 为 UTC 字符串 YYYY-MM-DDTHH:MM:SSZ，开始严格早于结束。tables 为非空表对象数组|
|表|id 为全局唯一字符串，inserts、updates、deletes 为同一窗口受影响行次数。indexes 为索引对象数组，可空|
|表与索引|actual_bytes 为实际字节，ideal_bytes 为理想字节，不得超过实际。表空间不含索引|
|索引|id 为表内唯一字符串，columns 为有序非空字符串数组，列名不可重复。predicate 为过滤条件字符串，默认空串表示无过滤|
|索引|unique、constraint 为布尔值，分别标识唯一性与约束依赖。idx_scan 为窗口扫描次数，resident_bytes 为快照缓冲池驻留字节，不得超过实际|

字符串须可打印、无首尾空白，只有 predicate 可空。拒绝 C0、DEL 和 C1 控制字符，包括经 JSON 转义的字符。

计数与字节接受值为非负整数的 JSON 数字或数字字符串。整数部分为 1 至 30 位 ASCII 数字，
可带 1 至 12 位全零小数，负零归零。裸数字遵循 JSON 语法，字符串允许前导零，前导零计入位数。
两种写法均精确保留整数值，拒绝超过 30 位的整数部分、指数记法、非有限值和布尔值。
例如将示例中的 inserts 换成 30 个连续的 9，无论是否加引号或附加 `.00`，
churn 均为 `1000000000000000000000000000999`，仍为 WARN。

## 规则与边界

阈值均为拟议 / PENDING_POLICY_PARAM。只输入可比较的同构 B-tree，排序、列方向、
操作符类、包含列及其他未建模属性须一致。按表隔离，列与谓词逐字符区分大小写，不解析 SQL。

|条件|结论|
|---|---|
|有序列、predicate、unique 相同|DUPLICATE。优先保留 constraint，再按扫描降序、ID 升序选代表。其余普通索引 CRITICAL，唯一或约束索引仅 WARN 复核|
|同谓词的非唯一代表之间，非约束短键为严格左前缀|LEFT_PREFIX WARN，指向最长覆盖者，同长按 ID 升序。唯一性及约束语义不能由前缀替代|
|窗口写入 < 10000，或扫描 > 0，或唯一或约束|不列入回收候选|
|窗口写入 ≥ 10000 且零扫描，非唯一且无约束|UNUSED WARN，每个候选只累计一次，重复或覆盖告警本身不计入回收|
|膨胀率 ≤ 30% / > 30% 且 ≤ 50% / > 50%|依次为无告警、BLOAT WARN、BLOAT CRITICAL。表评估 VACUUM，索引评估 REINDEX|

左前缀按谓词分树匹配，共享相同的列前缀。树节点数随不同前缀数线性增长，不额外限制索引列数。
膨胀率为 (实际 − 理想) / 实际，按原始值判定。实际为零时理想也须为零，比例为 null。
这是空间估算，无法直接推断死元组数量。回收上限按候选实际和驻留字节分别汇总，1 GB 为十亿字节。
不再叠加膨胀空间。变更前复核统计重置、低频查询、依赖与业务周期，不自动执行任何数据库操作。

## JSON 输出

所有计量值为十进制字符串，去掉多余小数零。百分数显示至多六位小数，ROUND_HALF_UP。

- 根含 title、disclaimer、status（最高等级 OK / WARN / CRITICAL）、start、end、tables 及 policy。
  policy 含 tag、heavy_churn、warn_pct、critical_pct。
- 表含 id、actual_bytes、ideal_bytes、excess_bytes（实际减理想）、bloat_pct（百分数或 null）、
  churn（三类写入行次之和）、write_multiplier（1 加索引数）、projected_multiplier（扣除候选数）、
  logical_writes（churn 乘当前倍数）、avoidable_writes（churn 乘候选数）、reclaim_disk_gb、
  reclaim_ram_gb、indexes 和 alerts。即使无写入也显示结构倍数，此时写入次数为零。
- indexes 每项含全部索引输入字段（补全 predicate）、excess_bytes、bloat_pct 和布尔值 candidate。
- alerts 每项含 level、code（见规则表）、index_id（表告警为 null）、covered_by（重复或前缀的代表 ID，其他为 null）、message。
- Markdown 展示窗口、规则、逐表估算、空间明细及告警。逻辑模型假定每行写表一次并维护每个索引一次，
  未计过滤命中率、更新跳过、页分裂、日志与缓存替换，不能代表实测物理 I/O。候选之间可能互有依赖。

## 资源索引

- `engine.py` 提供离线 CLI、演示和报告。
- `test_engine.py` 覆盖规则、宽索引、文件输入、示例与 CLI 退出码，在当前进程内运行脚本入口。
