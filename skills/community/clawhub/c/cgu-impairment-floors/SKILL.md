---
name: cgu-impairment-floors
display_name: "资产组减值分摊与单项下限"
version: "1.0.0"
description: "Allocate CGU impairment to goodwill first, then by carrying amount subject to individual floors. Report any shortfall."
description_zh: "按商誉优先、单项下限约束测算资产组减值并核对未分摊缺口。"
---
# 资产组减值分摊与单项下限

适用于单个资产组减值试算、单项触底复核、分摊差额核对。仅作辅助测算，不构成最终审计结论或入账依据。
全部单项下限均标为 **拟议 / PENDING_POLICY_PARAM**，须自行核实估值、范围和下限依据。
不推导估值、识别资产组或处理转回。仅支持非负金额，商誉单列，不重复计入资产。

## 使用示例

在仓库根目录运行，需 Python 3.10+，仅用标准库。将下方 JSON 保存为 input.json。

```json
{
  "goodwill": "20.00",
  "value_in_use": 65,
  "fair_value_less_disposal_costs": 70,
  "assets": [
    {"id": "A", "book": 60, "floor": 50},
    {"id": "B", "book": 40, "floor": 10}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例账面合计 120.00，可收回 70.00，应减值 50.00。先抵减商誉 20.00，A 触底分摊 10.00，B 分摊 20.00。仅 WARNING，退出 0。
内置演示缺口 8000.00，普通模式退出 0，严格模式退出 2。

- --demo 与 --input 路径必须二选一。--format 可取 json 或 md（默认）。-h 或 --help 查看帮助。
- 有效输入默认退出 0。--strict-exit 仅在 CRITICAL 时改为 2。参数或输入错误向标准错误流输出提示，退出 1。

## JSON 输入

UTF-8（允许 BOM）。对象字段均必填，禁止额外字段、重复键。金额单位元，接受普通十进制 JSON 数字或字符串，
整数部分 1 至 24 位，小数部分可省略或为 1 至 2 位，仅限 ASCII 数字。允许负零并归零，拒绝布尔值、指数、非有限数、空白和正号。

|字段|含义|
|---|---|
|goodwill|商誉账面金额|
|value_in_use|使用价值|
|fair_value_less_disposal_costs|公允价值减处置费用|
|assets|1 至 1000 个资产对象，按输入顺序输出|
|assets[].id|区分大小写的唯一字符串，1 至 64 字符，无首尾空白。须满足 Python `str.isprintable()`，拒绝 C0、DEL、C1 等控制字符，保留内部连续空格|
|assets[].book / floor|单项账面金额及下限|

## 规则与边界

|条件|处理|
|---|---|
|floor > book|拒绝输入|
|floor = book|无可分摊空间，初始触底不预警|
|含商誉账面合计 ≤ 两种回收金额较高值|减值为零|
|账面合计 > 可收回金额|差额为应减值额，先抵减商誉，最多减至零|
|剩余减值按原账面占比的份额 ≥ 单项可减空间|同轮冻结这些资产，扣除可减空间后对其余资产重算|
|各份额均小于可减空间|按比例分摊至分，调平尾差|
|本次抵减后达到下限|WARNING，含调分后触底|
|空间耗尽且仍有缺口|CRITICAL，保留未分摊额|

Decimal 精度 80，比较触底时交叉相乘。最终份额按 ROUND_HALF_UP 到分。
少分时优先补给精确份额减已分金额最大的项，同差按输入顺序。多分时反向排序逐项扣分。

## JSON 输出

金额均为两位小数字符串。

|字段|含义|
|---|---|
|policy / disclaimer|拟议标记与辅助工具声明，均为字符串|
|goodwill / value_in_use / fair_value_less_disposal_costs|输入金额|
|book_total / recoverable / impairment|含商誉账面合计、可收回金额、应减值额|
|goodwill_loss / goodwill_closing|商誉抵减额、余额|
|asset_loss / allocated|单项合计抵减额、含商誉已分摊额|
|shortfall / closing_total|应减值减已分摊、含商誉账面合计减已分摊|
|assets[]|对象含 id、book、floor、loss（分摊）、closing（期末）、at_floor（期末等于下限的布尔值）|
|alerts[]|对象含 level、code、asset_id、message（中文说明）。WARNING 对应 AT_FLOOR 和资产 ID，CRITICAL 对应 SHORTFALL 和 null。无预警为空数组|

## Markdown 输出

默认报告依次列出测算结果、单项明细和风险提示。明细和 AT_FLOOR 提示用相同的行内代码显示资产 ID。
保留符合 Python `str.isalnum()` 的字符和连字符 `-`，其余字符按 UTF-8 逐字节写成大写十六进制 `%HH`。
每个空格显示为 `%20`，连续两个空格显示为 `%20%20`。`__A__` 显示为 `%5F%5FA%5F%5F`，原文 `%20` 显示为 `%2520`。
按 UTF-8 做一次百分号解码即可还原 ID。JSON 中的 `id` 和 `asset_id` 保留原值。

## 资源索引

- engine.py 提供命令行、内置演示、分摊和报表。
- test_engine.py 覆盖边界、守恒、输入校验与命令行。
