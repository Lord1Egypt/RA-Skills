---
name: db-bloom-filters
display_name: "分层布隆过滤器内存分配"
version: "1.0.0"
description: "Minimize expected false reads across tables under a fixed integer block budget."
description_zh: "根据各表键数、缺失查询量和哈希次数，用动态规划分配布隆过滤器内存并估算节省的误读。"
---
# 分层布隆过滤器内存分配

适用于分层存储容量规划、缺失查询开销估算和块预算复核。仅供辅助参考，估算值不代表实测结果，不构成最终审计结论。

## 使用示例

在仓库根目录运行，Python 3.10+，仅标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--format` 支持 json 或 md（默认）。`-h` 或 `--help` 查看帮助。
正常返回 0，参数或输入无效返回 1。启用 `--strict-exit` 时存在 CRITICAL 仍输出完整报告并返回 2。
演示中 L0、L1、L2 分别获得 1、2、0 块，L2 触发预警。

将下列脱敏示例作为 input.json（UTF-8，可带 BOM）。

```json
{
  "block_bits": 100,
  "budget_blocks": 1,
  "tables": [
    {"table_id": "A", "keys": 100, "absent_lookups": 10, "hashes": 1},
    {"table_id": "B", "keys": 20, "absent_lookups": 0, "hashes": 2}
  ]
}
```

A 获 1 块，B 获 0 块。基线为 10 次，预计误读 6.321205588286 次，节省 3.678794411714 次，无预警，返回 0。

## 输入与边界

根对象及每个表对象仅接受下列必填字段。拒绝重复字段。计数可用普通十进制 JSON 数字或数字字符串，最长 64 字符，允许负号及全零小数部分，负零归零。拒绝布尔、指数、非有限数、空白和非整数。

|位置|字段|含端点的范围或规则|
|---|---|---|
|根|block_bits|每块位数，1 至 10²⁴|
|根|budget_blocks|总块数 B，0 至 2048|
|根|tables|数组，表数 T 为 1 至 128，T × B² ≤ 12000000|
|表|table_id|唯一字符串，1 至 128 个字符，区分大小写，无首尾空白、C0、DEL、C1、Zl、Zp 或代理码点|
|表|keys|键数 n，1 至 10²⁴|
|表|absent_lookups|同一观测期的缺失查询量 q，0 至 10²⁴|
|表|hashes|每键哈希次数 k，1 至 128|

上述上限为本地计算资源与精度限制。风险规则均为拟议 / PENDING_POLICY_PARAM。

|分配位数 m|缺失查询量|误报率 p|风险|
|---|---|---|---|
|0|0|1|无|
|0|大于 0|1|CRITICAL，NO_FILTER|
|大于 0|任意有效值|（1 − exp(−kn/m)）ᵏ|无|

## 算法与输出

每次误报按一次误读计。全量分完 B 块，m 为块数乘每块位数。按表 ID 的 Unicode 码点升序排列。
对每个后缀和剩余预算 b，枚举当前表块数 x 从 b 到 0，最小化当前 q × p 加后缀在 b − x 块下的最小误读。
末表取得全部余量。相等时优先让较小 ID 多取块。时间 O(TB²)，回溯空间 O(TB)。
Decimal 工作精度 100 位，ROUND_HALF_UP，按内部精度优化，极端概率可能饱和或产生数值平局。
概率与期望次数以普通十进制字符串输出，最多 12 位小数，去末尾零。汇总后独立舍入，可能与展示行之和有尾差。

JSON 根对象字段如下，Markdown 按同一口径列出汇总、明细与风险。

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议 / PENDING_POLICY_PARAM 标记、辅助工具声明|
|block_bits、budget_blocks|整数，输入的块位数与预算|
|baseline_reads|整数，无过滤器时的误读总量 Σq|
|false_reads、saved_reads|十进制字符串，Σ(q × p) 及相对基线节省量|
|allocation|按 ID 升序的对象数组，每项含 table_id（字符串）、keys、absent_lookups、hashes、blocks、bits（整数，后两项为分配块数和位数）、false_positive_rate、false_reads、saved_reads（十进制字符串，依次为 p、q × p、q − q × p）|
|alerts|对象数组，无风险为空。每项含字符串 level（CRITICAL）、code（NO_FILTER）、table_id（表 ID）|

估算假定哈希均匀独立，未计缓存命中、元数据和哈希计算成本。仅处理脱敏汇总数据。

## 资源索引

- `engine.py` 提供离线 CLI 和演示。
- `test_engine.py` 提供边界、分配与 CLI 回归测试。
