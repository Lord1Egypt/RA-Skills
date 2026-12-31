---
name: factory-campaign-wheel
display_name: "混线生产循环切换最优排序"
version: "1.0.0"
description: "Find the lexicographically first minimum-cleaning cycle and compare it with a supplied sequence."
description_zh: "按有向清洗分钟优化混线生产循环，计入回程并核算每轮节省。"
---
# 混线生产循环切换最优排序

适用于单线、每轮每种产品恰生产一次、换产时间只取决于相邻产品的排程。
仅作排产辅助工具，不构成最终审计结论，清洗工艺与可行性须人工复核。
不建模批量、交期、禁行切换、设备并发或历史残留。

## 使用示例

在仓库根目录使用 Python 3.10+。以下为内置演示的等价输入，可另存为 `case.json`。

```json
{
  "products": ["C", "A", "B"],
  "sequence": ["C", "B", "A"],
  "limit_minutes": "20",
  "arcs": [
    {"from":"A","to":"B","minutes":"4.5"},
    {"from":"B","to":"C","minutes":5},
    {"from":"C","to":"A","minutes":6},
    {"from":"A","to":"C","minutes":9},
    {"from":"C","to":"B","minutes":8},
    {"from":"B","to":"A","minutes":7}
  ]
}
```

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json
```

原序列 C → B → A → C 共 24 分钟，最优 A → B → C → A 共 15.5 分钟，节省 8.5 分钟。
依次触发 OVER_LIMIT 与 SAVINGS。上述命令退出码依次为 2、0、0。

`--demo` 与 `--input 路径` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 使 CRITICAL 返回 2，其余成功返回 0。输入或参数错误始终返回 1，错误写入标准错误流。
`-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8（允许 BOM）对象，各层禁止重复键和额外字段。

|字段|类型与约束|
|---|---|
|products|必填，1 至 15 个互异产品 ID 的数组|
|sequence|必填，全部 ID 的排列，不重复填写回程起点|
|arcs|必填，恰好 n(n−1) 个对象，每对不同 ID 的每个方向各一次|
|arcs[].from、arcs[].to|必填，起点和终点 ID，须已登记且不同|
|arcs[].minutes|必填，该方向清洗分钟|
|limit_minutes|可选，原序列每轮分钟上限，拟议 / PENDING_POLICY_PARAM，省略即不检查|

ID 为非空字符串，禁止首尾空白、C0、DEL、C1、行分隔符、段分隔符和孤立代理码。
分钟为非负 JSON 十进制数或数字字符串，整数部分 1 至 100 位 ASCII 数字，可带小数点及 1 至 100 位小数。
允许负零并归零。禁止正号、空白、指数、非有限值、布尔值与 null。
数字字符串可含前导零，未加引号的数字须符合 JSON 数字语法。指数禁令仅适用于分钟，`1E3` 可作产品 ID。

## 算法与边界

按 Unicode 码点区分大小写排序，最小 ID 固定为最优循环起点。
子集动态规划以当前位置和未访问集合为状态，取下一跳清洗时间与剩余最优时间之和的最小值。
空集合直接计回程，同值选最小下一跳并依次重建。时间 O(n²·2ⁿ)，空间 O(n·2ⁿ)。

|条件|结果|
|---|---|
|单产品|arcs 为空，循环首尾同一 ID，耗时 0|
|产品数小于 1 或超过 15，缺弧、重弧、自环或排列冲突|输入无效|
|原耗时小于或等于上限|无超限提示|
|原耗时大于上限|CRITICAL / OVER_LIMIT|
|原耗时大于最优耗时|WARNING / SAVINGS，可与超限同时出现|
|原耗时等于最优耗时|即使起点或路径不同也无节省提示|

全部分钟用 Decimal 精确累加、比较和相减，仅输出时 ROUND_HALF_UP 至两位小数并去尾零。
各项独立舍入，显示值可能无法反映微小差异。

## Markdown 输出（默认）

报告列出产品数、拟议上限、含回程的原序列与最优序列、每轮节省分钟和提示。
路径以 ` → ` 分隔 ID。为防止渲染时合并空格或将 ID 解析为强调等格式，路径按以下规则显示。

- 保留 Python `str.isalnum()` 识别的字母和数字。
- 除百分号外，ASCII 标点在 Markdown 源码中加反斜杠转义。例如 `A → \_A\_ → A` 渲染后中间的 ID 为 `_A_`。
- 其他字符按 UTF-8 字节逐个写成大写十六进制 `%HH`，包括空格 `%20`、百分号 `%25` 和 ID 内的箭头 `%E2%86%92`。出现此类编码时，报告附还原提示。

例如 `A B`、`A  B`（两个空格）和字面量 `A%20B` 分别显示为 `A%20B`、`A%20%20B` 和 `A%2520B`。
从渲染后的路径按分隔符拆分，再对每个 ID 做一次 UTF-8 百分号解码即可还原。JSON 始终保留原始 ID。

## JSON 输出

|字段|类型与含义|
|---|---|
|policy、disclaimer|字符串，拟议 / PENDING_POLICY_PARAM 标记和辅助工具声明|
|product_count|整数，产品数|
|original_cycle、optimal_cycle|ID 数组，均追加起点，原序列保留输入起点|
|original_minutes、optimal_minutes、savings_minutes|十进制字符串，原耗时、最优耗时、原耗时减最优耗时|
|limit_minutes|十进制字符串，未设置为 null|
|alerts|数组，每项含字符串 level、code、message，依次为等级、代码、中文提示，无提示时为空数组|

## 资源索引

- `engine.py` 提供命令行、内置示例和报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
