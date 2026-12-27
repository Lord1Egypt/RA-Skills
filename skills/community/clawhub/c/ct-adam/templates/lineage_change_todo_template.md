# 血缘变更影响待办清单（K6 · `metadata_lineage.py --diff`）

> 用途：承接血缘快照比对结果——变更概览 + 影响传播 + 待办清单（按严重度排序）。
> 🔴 `owner` 由人工分配，`status` 恒为 `PENDING`——脚本只产清单，不代判。
> 纪律：哈希一律按内容重算；仅信文件声明的 hash 会被「改内容不改 hash」绕过。

## 1. 快照比对元信息

| 项 | 内容 |
|---|---|
| 旧快照 | `<out/lineage_snap_old.json>` |
| 新快照 | `<out/lineage_snap_new.json>` |
| 比对时间 | `<YYYY-MM-DDTHH:MM:SS+08:00>` |
| 图哈希（旧 → 新） | `<sha256_old>` → `<sha256_new>`（按内容重算） |
| 事务日志 | `<out/txn.log>`（append-only） |
| CI 门禁 | `--fail-on-change`：有变更退出码 2 |

## 2. 变更概览

| 类型 | 实体 | 详情 |
|---|---|---|
| `<node_added / node_removed / edge_added / edge_removed>` | `<ADAM:ADSL.AGEGR1>` | `<变更摘要>` |

## 3. 影响传播（传递闭包）

| 起点 | 受影响 ADaM 变量 | 受影响 TFL |
|---|---|---|
| `<SDTM:VS.STRESN>` | `<ADVS.AVAL → BASE → CHG → PCHG → TRACE>` | `<TFL:ARD:...>` |

## 4. 待办（按严重度排序 · owner 待分配 · PENDING）

| ID | severity | kind | entity | owner | status |
|---|---|---|---|---|---|
| `<TODO-001>` | `<critical / high / medium / low>` | `<kind>` | `<node or edge>` | `<待分配>` | `PENDING` |
| `<TODO-002>` | `<...>` | `<...>` | `<...>` | `<待分配>` | `PENDING` |

> 严重度由脚本按变更类型给出；owner 与裁决必须人工填写，不得由 AI/脚本代判。

## 5. 校验入口

```bash
python scripts/metadata_lineage.py --snapshot --out out/lineage_snap.json --txn-log out/txn.log
python scripts/metadata_lineage.py --diff out/lineage_snap_old.json out/lineage_snap_new.json \
  --out out/change_impact.md --txn-log out/txn.log
python scripts/metadata_lineage.py --diff a.json b.json --fail-on-change
```
