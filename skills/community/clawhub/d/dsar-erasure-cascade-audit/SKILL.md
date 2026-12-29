---
name: dsar-erasure-cascade-audit
display_name: "GDPR / 个保法数据留存期限、删除权（Right to Erasure）级联墓碑与遗留副本审计器"
version: "1.0.0"
description: "Audit deletion propagation, retention overrides and erasure response times from a local snapshot."
description_zh: "从脱敏快照检查删除链路、保全冲突及删除请求响应时限。"
---
# 删除权级联审计

用于删除流程上线前、恢复演练后或定期复核。仅作隐私运营辅助工具，不构成法律意见或最终审计结论。
所有留存上限和响应窗口均为**拟议 / PENDING_POLICY_PARAM**，由使用方核定，无内置法定期限。

## 使用示例

从仓库根目录运行，Python 3.10+，仅标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input snapshot.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一，PATH 为 UTF-8 JSON 文件或 `-`（标准输入）。
`--format json|md` 默认 json。有效输入默认退出 0，开启 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARN 或无发现退出 0。参数或输入无效退出 1，错误写入标准错误。帮助用 `-h` 或 `--help`。

snapshot.json 示例，预期无发现，记录龄期 30 天，工单耗时 1 个工作日，达标率 100.00%，退出 0。

```json
{
  "as_of": "2026-03-31",
  "stores": [
    {"id":"P","kind":"primary","pii":true,"hook":"delete","restore_safe":true},
    {"id":"S","kind":"search","pii":true,"hook":"anonymize","restore_safe":true}
  ],
  "edges": [{"source":"P","target":"S","tombstone":true}],
  "records": [{"id":"R","store":"S","created":"2026-03-01","purged":null,"cap_days":30,"holds":[]}],
  "tickets": [{"id":"T","opened":"2026-03-27","completed":"2026-03-31","basis":"working","window_days":15}],
  "holidays": ["2026-03-30"]
}
```

## 输入约定

示例每层字段均必填，拒绝额外字段、重复键和重复 ID。各数组可空，stores 除外。
JSON 键名和字符串值解码后不得含控制字符（U+0000–U+001F、U+007F–U+009F）。字符串外允许 JSON 标准空白。
ID 在各自数组内区分大小写，须匹配 `[A-Za-z][A-Za-z0-9_-]{0,47}`，排除任意大小写的 NaN、Inf、Infinity。
日期统一 YYYY-MM-DD，as_of 为快照日。天数用普通十进制数或数字字符串，数值须为整数，上限 3652059，禁止布尔和非有限值。JSON 数字和数字字符串均禁止指数写法。

- stores 为存储清单。kind 取 primary 主库、replica 读副本、warehouse 数仓、search 索引、cache 缓存、export 对象导出、processor 处理方。恰有一个 primary 且含个人信息。pii 和 restore_safe 分别为含个人信息、恢复时能防止数据复现的布尔声明。hook 取 delete、anonymize 或 none。
- edges 为有向复制边。source、target 引用不同存储，同向组合唯一。tombstone 为是否传递删除标记的布尔值。
- records 为个人信息记录。store 引用 pii 为真的存储。created ≤ purged（未清除填 null，按快照日计）≤ as_of。cap_days ≥ 0，填已核定用于比对的业务或法定留存上限。holds 每项为 `{"kind":"legal","start":"2026-03-01","end":null}`，kind 取 legal 保全或 tax 财税留存，start ≤ end，end 可为 null 表示持续。
- tickets 为删除请求。opened ≤ completed（待办填 null，按快照日计）≤ as_of。window_days ≥ 1。basis 取 calendar 自然日或 working 工作日。holidays 为不重复的额外休息日。

## 规则和边界

|检查|判定|
|---|---|
|图遍历|允许多跳、汇合和环路。沿全部边检查主库可达性，沿任一断链边的目标及其下游标记 gap，正常旁路不消除风险。|
|存储|仅对 pii 为真的节点报警。不可达 ORPHAN、无钩子 NO_HOOK、断链 TOMBSTONE_GAP、恢复不安全 RESTORE_RISK 均为 CRITICAL，可并发。|
|龄期|自然日差小于或等于上限不报过期。超过且尚未清除、无覆盖时 EXPIRED 为 CRITICAL。|
|覆盖|任一覆盖区间两端均含。清除日落入区间即 HOLD_BREACH（CRITICAL），未清除且快照日受保护则 HELD（WARN），优先于过期。|
|耗时|不计申请日，计结束日。工作日排除周六、周日及 holidays。同日为 0。|
|窗口|小于或等于窗口，完成为 PASS，待办为 OPEN（WARN）。大于窗口均为 LATE（CRITICAL）。|
|达标率|PASS / (PASS + LATE) × 100，ROUND_HALF_UP 保留两位，无可评估工单为 null。|

## 输出

JSON 顶层字段如下，所有计算值及规范化天数均为十进制字符串，负零转为 0。

- title、policy、disclaimer、as_of 分别为标题、拟议标记、免责声明及快照日。
- stores 保留输入各项，增加 reachable、gap 布尔值。
- records 保留输入各项，规范化 cap_days，增加 age_days 和 covering（清除日或快照日生效的 kind 数组）。
- tickets 保留输入各项，规范化 window_days，增加 elapsed_days 和 status（PASS、OPEN、LATE）。
- sla 含 passed、evaluated、compliance_pct（百分数不带百分号或 null）。
- findings 每项含 level（CRITICAL 或 WARN）、code（上表代码）、subject（对应对象 ID）、message（中文说明）。

Markdown 提供风险提示、级联路径、留存与工单表格。风险对象、存储、记录、工单及存储引用的 ID 均以行内代码显示，保留下划线等原始字符。JSON 中的 ID 保持原值。

仅分析申报快照，无法发现清单外副本、验证钩子执行或判定匿名化有效性。按日计算，不推断调休补班、延期或适用法律。已清除记录仅回查清除日的覆盖冲突。

## 资源索引

- `engine.py` 为离线审计入口，结果输出至标准输出。
- `test_engine.py` 包含边界、CLI 和本文示例回归测试。
