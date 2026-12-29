---
name: multi-level-mrp
display_name: "多层物料净需求展开"
version: "1.0.0"
description: "Net dated requirements and explode planned releases through a shared bill of materials."
description_zh: "按日抵扣库存和已排到货，按批量补足缺口，依提前期向共享子件展开。"
---
# 多层物料净需求展开

适用于有独立需求、物料清单和到货计划时的备料复核。仅作计划辅助工具，不构成最终审计结论或下单指令。
批量和提前期均为拟议 / PENDING_POLICY_PARAM，须由使用方确认。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input plan.json --format json --strict-exit
```

`--demo` 与 `--input` 必选其一。输入为 UTF-8 JSON 文件（可带 BOM），路径 `-` 读取标准输入。
`--format` 可选 json 或 md，默认 md。正常返回 0，输入、参数或读取错误向标准错误输出并返回 1。
指定 `--strict-exit` 时，含 CRITICAL 的报告返回 2，演示包含零批量，以上三例分别返回 2、0、0。

将以下内容保存为 plan.json 即可运行第三例。

```json
{
  "items": [
    {
      "id": "A", "stock": 2, "lot": 5, "lead_days": 2,
      "demand": [{"date": "2026-05-10", "qty": 9}],
      "receipts": [{"date": "2026-05-10", "qty": 1}],
      "children": [{"id": "B", "usage": "1.5"}]
    },
    {
      "id": "B", "stock": 3, "lot": 4, "lead_days": 1,
      "demand": [], "receipts": [], "children": []
    }
  ]
}
```

A 在 5 月 10 日缺 6，计划到货 10，5 月 8 日投放，期末余 4。
B 在 5 月 8 日毛需求 15，计划到货 12，5 月 7 日投放。

## 输入约束

示例给出完整结构。各字段必填，拒绝多余或重复键。顶层 items 为非空物料数组。

|物料字段|约束|
|---|---|
|id|唯一且区分大小写，1 至 64 个 Unicode 字母、数字、下划线、点或连字符|
|stock|最早事件前库存|
|lot|补货批量倍数|
|lead_days|整数自然日，0 至 3652058，投放日不得早于 0001-01-01|
|demand、receipts|独立需求、已排到货，各为可空数组。元素含 date（YYYY-MM-DD）和 qty（数量），分别按日期非降序，同日累加|
|children|可空数组。元素含 id（已定义的子件，同一父件下唯一）和 usage（正单耗）|

数值接受非负十进制 JSON 数字或数字字符串，使用 ASCII 数字，整数部分 1 至 30 位，小数部分可省略或为 1 至 6 位。
负零归零，拒绝布尔值、非有限数及数字字符串中的空白。JSON 数字和数字字符串均拒绝科学计数法（e 或 E）。
所有字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

## 计算与边界

按拓扑顺序处理，每轮就绪物料按 ID 排序。每件按需求与到货日期的并集逐日结转。
毛需求包含独立需求和各父件投放量乘单耗，子件需求日为父件投放日。

|条件|处理|
|---|---|
|毛需求小于、等于期初加当日已排到货|分别结余、清零，均无投放|
|毛需求大于可用量|净缺口为差额，整批按原量，否则向上补足至批量倍数|
|计划到货为正|按到货日减提前期投放等量，仅该投放向下展开|
|批量为零或存在循环|分别报 ZERO_LOT 或 CYCLE（展示一条环路），暂停问题件和全部下游，其余继续|
|负值、日期逆序或投放越界|输入无效|

期末等于可用量加计划到货减毛需求。内部 Decimal 精度为 4096 位有效数字，运算需要舍弃非零位或取余时整数商超过 4096 位均报输入无效。
仅输出时按 ROUND_HALF_UP 保留最多六位小数，去掉小数末尾的零。显示小数位不占用计算精度，4096 位整数可完整输出。
微量需求显示可能为零，内部仍按精确值排产。
不考虑工作日、产能、损耗、安全库存或替代料。

## 输出结构

Markdown 按风险提示、暂停清单（如有）和分物料计划展示。预警说明、暂停清单及计划标题中的物料 ID 均转义下划线，避免渲染为强调格式。无投放时投放日显示为“—”。

JSON 保留原始物料 ID，输出对象包含以下字段。

- title、policy、disclaimer 分别为标题、参数标记和辅助用途声明字符串。
- alerts 为对象数组，每项含 level（CRITICAL）、code（ZERO_LOT 或 CYCLE）、message（中文说明）。
- blocked 为按 ID 排序的暂停物料字符串数组。
- plans 为已核算物料数组，每项含 id 和 rows（无事件时为空数组）。
- rows 每项含 date（事件日）、opening（期初）、scheduled（已排到货）、gross（毛需求）、shortage（净缺口）、planned（计划到货兼投放量）、release_date（投放日，无投放为 null）、closing（期末）。日期为 YYYY-MM-DD，数量为十进制字符串。

## 资源索引

- `engine.py` 提供命令行、演示与报告。
- `test_engine.py` 在同一进程内验证计算、输入校验、示例和命令行退出码，不启动子进程。
