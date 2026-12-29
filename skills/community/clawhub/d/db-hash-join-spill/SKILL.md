---
name: db-hash-join-spill
display_name: "哈希连接分区溢写量测算"
version: "1.0.0"
description: "Estimate retained hash partitions and one-pass spill writes and rereads. Flag unmatched IDs."
description_zh: "按优先级估算哈希连接驻留量、两侧溢写与重读字节数，标记未配对分区。"
---
# 哈希连接分区溢写量测算

适用于执行计划容量评估和分区清单复核。内存预算及膨胀倍数均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须人工复核，不作为最终审计结论。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 UTF-8 文件 `case.json`。

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "memory_bytes": 100,
  "expansion": "1.25",
  "build": [
    {"id":"A","bytes":60,"priority":1},
    {"id":"B","bytes":30,"priority":2},
    {"id":"C","bytes":20,"priority":3}
  ],
  "probe": [
    {"id":"C","bytes":15},
    {"id":"A","bytes":50},
    {"id":"B","bytes":70}
  ]
}
```

A 占 75，B 需 37.5，超过剩余 25，C 恰好占满剩余空间。
B 写入 100、重读 100，总计 200 字节，仅 WARNING，严格模式返回 0。
内置演示另含未配对 P4，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认为 json。
有效输入通常返回 0，加 `--strict-exit` 且出现 CRITICAL 时返回 2，仍输出报告。
输入或参数无效返回 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

## JSON 输入

所有字段必填，禁止多余字段和重复键。仅使用脱敏 ID。

|字段|约束|
|---|---|
|memory_bytes|非负整数，可供构建侧驻留的字节数|
|expansion|大于等于 1 的十进制倍数|
|build|对象数组，每项含 id、bytes、priority|
|probe|对象数组，每项含 id、bytes|
|id|字符串，1 至 64 个英文字母、ASCII 数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字，区分大小写，同侧唯一|
|bytes、priority|非负整数，分别表示原始字节数和优先级|

两数组不能同时为空。数值接受 JSON 数字或相同写法的字符串，整数部分最多 30 位，
小数最多 12 位，整数允许全零小数部分，负零归零。禁止前导多余零、加号、空白、指数、非有限值及布尔值。

## 判断与边界

按 ID 精确匹配，按 priority 升序处理，同级按 build 输入顺序。
膨胀占用为构建原始字节数乘 expansion。决策使用精确值。

|条件|处理|
|---|---|
|缺少任一侧|CRITICAL，排除该 ID，汇总仅覆盖已配对分区|
|占用小于剩余内存|RETAIN，扣减占用|
|占用等于剩余内存|RETAIN，剩余为 0，包括零占用|
|占用大于剩余内存|SPILL，WARNING，不扣内存，继续检查后续分区|

溢写分区两侧原始字节各写一次、重读一次。驻留分区临时 I/O 为零。
不含初次扫描、递归再分区、压缩、块对齐或其他执行器开销。结果不代表实测性能。

## JSON 输出

数值均为普通十进制字符串，去除小数末尾零，容量均以字节计。

|顶层字段|含义|
|---|---|
|policy、disclaimer|拟议标记和辅助测算声明，均为字符串|
|expansion、memory_bytes|规范化输入参数|
|used_bytes、remaining_bytes|精确驻留占用和剩余内存|
|build_write_bytes、probe_write_bytes|两侧各自的溢写量|
|write_bytes、reread_bytes、io_bytes|两侧合计写入、等量重读、写入与重读之和|
|partitions|按处理顺序排列的配对明细数组|
|alerts|预警对象数组，无预警时为空数组|

每项明细含 id、priority、build_bytes、probe_bytes（两侧原始量）、
footprint_exact（精确占用）、footprint_bytes（ROUND_HALF_UP 取整展示）、
action（RETAIN 或 SPILL）、remaining_bytes（处理后精确余额）、write_bytes、reread_bytes（该分区两侧合计）。

每项预警含 id、level、code。WARNING 对应 SPILL，CRITICAL 对应
MISSING_BUILD（缺构建侧）或 MISSING_PROBE（缺探测侧）。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行引擎。
- `test_engine.py` 覆盖边界、输入校验、文档示例与命令行。
