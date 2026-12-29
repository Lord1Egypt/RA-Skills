---
name: erasure-stripe-rebuild
display_name: "纠删码条带容量与重建读取量"
version: "1.0.0"
description: "Estimate single-object erasure coding capacity and recoverable stripe reads."
description_zh: "按单对象条带计算填充、校验、计费容量及可重建读取量，标记超出容错上限的条带。"
---
# 纠删码条带容量与重建读取量

适用于存储容量复核和故障演练。仅作辅助测算，不构成最终审计结论或实际恢复保证。
容错参数统一标记为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录中运行，Python 3.10+，仅需标准库。将下列输入保存为 input.json。

```json
{
  "object_bytes": 17,
  "k": 2,
  "m": 2,
  "b": 4,
  "failures": [
    {"stripe": 0, "lost_shards": [0, 3]},
    {"stripe": 2, "lost_shards": [0, 1, 2]}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例输入共 3 条带，填充 7 字节，校验 24 字节，计费 48 字节。
条带 0 读取 8 字节，条带 1 完好，条带 2 不可重建。第一条命令返回 2。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
有效输入默认返回 0。加 `--strict-exit` 后，仅 CRITICAL 返回 2。
参数或输入无效返回 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

## 输入约定

UTF-8 JSON 对象，允许文件起始 BOM。如下字段全部必填，拒绝额外字段及重复键。

|字段|含义与约束|
|---|---|
|object_bytes|单对象字节数，正整数|
|k、m|每条带的数据片数、校验片数，均为正整数|
|b|单片字节数，正整数|
|failures|受损条带对象数组，完好时传空数组|
|failures[].stripe|唯一条带编号，从 0 到条带数减 1|
|failures[].lost_shards|该条带内丢失分片编号的非空数组，范围为 0 到 k+m 减 1，条带内不得重复|

数值可用 JSON 数字或字符串。整数部分为 1 到 100 位 ASCII 数字，可带负号和全零小数部分。
负零归零，按数值判重。拒绝负数、布尔值、非有限数、科学计数法及字符串内空白、控制字符。
条带及分片可乱序输入，按编号升序输出。未列条带视为完好。

## 规则与边界

设 S 为对象字节数，D=k×b，N=ceil(S/D)。计算使用 Decimal 和 ROUND_HALF_UP，
以整除实现精确向上取整。每条带按完整的 (k+m)×b 计费。

|条件|处理|
|---|---|
|0 < S < D、S = D、S = D+1|分别为 1、1、2 条带|
|丢失数为 0|完好，读取 0|
|丢失数大于 0 且小于 m，或等于 m|WARNING，每条受损条带仅读取一次 D，包括仅丢校验片及末条带|
|丢失数大于 m|CRITICAL，不可重建，读取量为 null，不计入合计|

## JSON 输出

所有数值输出为无小数部分的十进制字符串，单位为字节或计数。不可重建行的读取量除外。

|字段|内容|
|---|---|
|title、policy、disclaimer|技能标题、拟议参数标记、辅助工具声明，均为字符串|
|status|最高严重度，依次为 CRITICAL、WARNING、OK|
|object_bytes、k、m、b|规范化输入参数|
|stripe_count、stripe_data_bytes、stripe_charge_bytes|N、D、(k+m)×b|
|padding_bytes、parity_bytes、charged_bytes|N×D−S、N×m×b、S 加填充及校验|
|recoverable_stripes、unrecoverable_stripes|可重建受损条带数、不可重建条带数|
|rebuild_read_bytes|可重建受损条带数乘 D，仅为可恢复部分小计|
|failures|受损明细数组，每项含 stripe、lost_shards（编号数组）、lost_count（丢失数）、status（WARNING 或 CRITICAL）、read_bytes（读取字节或 null）|

假设任意 k 个完好分片足以恢复数据。未计元数据、压缩、去重、重试及写入开销。
不验证实际分片健康状况。

## 资源索引

- `engine.py` 提供 CLI 与内置演示。
- `test_engine.py` 提供边界、输入校验与命令行测试。
