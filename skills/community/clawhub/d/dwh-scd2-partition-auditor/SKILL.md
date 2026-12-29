---
name: dwh-scd2-partition-auditor
display_name: "数仓星型模型 SCD Type 2 拉链表时间重叠/断档检测与分区数据倾斜健康审计器"
version: "1.0.0"
description: "Audit dimension timelines, fact references, composite grains, partition skew and small files offline."
description_zh: "离线核查维表历史版本、事实外键和复合粒度，按行数与字节数评估分区或桶的倾斜。"
---
# 数仓星型模型 SCD Type 2 拉链表时间重叠/断档检测与分区数据倾斜健康审计器

适用于维表回灌后、事实装载后或分区整理前的脱敏快照核查。本工具仅辅助核查输入快照，不构成最终审计结论。

## 使用示例

在技能目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 json。
成功输出到 stdout，默认退出 0。加 `--strict-exit` 时 CRITICAL 退出 2，OK 或 WARN 退出 0。
参数或输入错误写 stderr，退出 1。演示含重叠、孤儿、粒度重复及两级倾斜。

将下列 UTF-8 JSON 保存为 snapshot.json。预期 WARN，行数倾斜 6 倍，微小分区占 66.666667%，小文件占 75%，严格模式退出 0。

```json
{
  "dimensions": [
    {"natural_key":"N1","surrogate_key":"K1","effective_from":"2025-01-01","effective_to":"2025-02-01","is_current":false},
    {"natural_key":"N1","surrogate_key":"K2","effective_from":"2025-02-01","effective_to":null,"is_current":true}
  ],
  "facts": [
    {"dimension_key":"K2","grain":["A","01"]}
  ],
  "partitions": [
    {"id":"P1","rows":10,"bytes":800,"file_sizes":[800]},
    {"id":"P2","rows":10,"bytes":900,"file_sizes":[900]},
    {"id":"P3","rows":60,"bytes":2400,"file_sizes":[400,2000]}
  ],
  "policy":{"warn_ratio":"5","critical_ratio":"10","tiny_bytes":1024}
}
```

## 输入契约

输入为 UTF-8 JSON（可带 BOM）。仅接收下列字段，拒绝重复 JSON 键和额外字段。字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的控制字符。标识符区分大小写，匹配 `[A-Za-z0-9_.=/:-]{1,128}`。

数值用普通十进制 JSON 数或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串。两种形式均拒绝科学计数法（`e` 或 `E`），包括零的指数写法。拒绝布尔值和非有限数。数值须非负且小于 10²⁴，非零值的小数部分最多 6 位（含末尾的零），数量和字节须为整数。正负零统一输出为 0。

|顶层字段|内容|
|---|---|
|dimensions|必填数组，可空。每行必填自然键 natural_key、代理键 surrogate_key（均为标识符）、effective_from、effective_to、布尔 is_current|
|facts|必填数组，可空。每行必填代理键引用 dimension_key 和有序非空标识符数组 grain，各行等长|
|partitions|必填非空数组，同一层级的分区或桶。每行必填唯一标识符 id、行数 rows、字节 bytes。正行数要求正字节。可选 file_sizes 为文件字节数组，须全表提供或全表省略，每行合计须等于 bytes|
|policy|可选对象，字段均可省略。warn_ratio 默认 5，critical_ratio 默认 10，满足 1 ≤ 预警 < 严重。tiny_bytes 默认 1048576，须为正。全部为拟议 / PENDING_POLICY_PARAM|

时间接受有效日期 YYYY-MM-DD（UTC 零点）或 YYYY-MM-DDTHH:MM:SSZ（秒可带 1 至 6 位小数）。小数部分右补零至微秒，例如 `2025-01-01T00:00:00.5Z` 与 `2025-01-01T00:00:00.500000Z` 相同。仅 effective_to 可为 null，表示无上界。

## 判定规则与边界

先按维表输入顺序核查代理键、当前标记和区间有效性。再按自然键升序（区分大小写的字典序）检查各组有效区间，组内按开始时间升序，同起点按输入顺序。区间左闭右开，每组从第二行起只与之前覆盖最远的有效区间比较一次。最后按事实表输入顺序核查外键和粒度，再依次核查行数和字节倾斜。告警按上述检查顺序输出。

|条件|结果|
|---|---|
|结束 ≤ 开始|CRITICAL INVALID_INTERVAL，跳过区间比较，仍参与键及当前标记核查|
|开始 < 前沿，或此前已有无上界区间|CRITICAL OVERLAP|
|开始 = 前沿 / 开始 > 前沿|连续 / WARN GAP|
|同一自然键多个 true / 全表代理键重复|CRITICAL MULTIPLE_CURRENT / DUPLICATE_SURROGATE|
|外键不存在 / 有序粒度元组重复|CRITICAL ORPHAN / DUPLICATE_GRAIN|
|倾斜倍数 ≤ 预警 / > 预警且 ≤ 严重 / > 严重|OK / WARN / CRITICAL，异常码 SKEW_ROWS 或 SKEW_BYTES|
|中位数为零|倍数为 null，峰值为正判 CRITICAL，全零为 OK 且 CV 为 null|
|字节 < tiny_bytes / ≥ tiny_bytes|计入微小分区或小文件 / 不计入，仅统计|

## JSON 输出

- status 取最高等级 OK、WARN、CRITICAL。disclaimer 为辅助工具声明。policy 含 tag（拟议 / PENDING_POLICY_PARAM）及三个生效阈值字符串。
- dimension_count 为维表行数。facts 含 count、orphan_count、orphan_pct（孤儿行数占事实行数的百分比）。
- partitions 含 count、tiny_pct（按分区个数）、file_count、small_file_pct（按文件个数），以及 rows 和 bytes 两个同构统计对象。无文件明细时两个文件指标均为 null。
- 统计对象含 max、max_ids（并列峰值标识符数组）、median（偶数取中间两值平均）、skew_ratio（最大值除以中位数）、cv（总体标准差除以均值）、level（同 status 枚举）。
- alerts 为数组，每项含 level（WARN 或 CRITICAL）、code（见表）、message（中文定位说明，行号从 1 起）。
- 计数为 JSON 整数，统计对象中的数值及百分比为十进制字符串。除数为零返回 null。比率、CV、百分比按 ROUND_HALF_UP 保留至多 6 位小数，判级使用未舍入的交叉乘积。

每次仅核查一张维表和一张事实表的一组外键关系。只检查代理键存在性，不推断事实发生时的版本归属、业务允许的断档或热点成因。输入数组在内存中处理。

## 资源索引

- `engine.py` 离线 CLI 与内置脱敏演示
- `test_engine.py` 标准库单元及命令行测试
