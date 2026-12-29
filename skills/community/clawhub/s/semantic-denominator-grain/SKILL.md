---
name: semantic-denominator-grain
display_name: "经营指标口径与分母核验"
version: "1.0.0"
description: "Compare two offline ratio definitions, audit join fanout and replay dashboard fixtures."
description_zh: "语义目录发布前，核对两版指标粒度、过滤、聚合与关联声明，按看板复算比值差。"
---
# 经营指标口径与分母核验

适用于指标迁移、看板对账及语义目录发版前的离线回归。规则、关联假设及默认或自定义容差均为**拟议 / PENDING_POLICY_PARAM**。仅作辅助核验，须经专业复核，不构成最终审计结论。

## 使用示例

在本目录用 Python 3.10+ 运行。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md，`--strict-exit` 启用严格退出，`-h` 或 `--help` 查看帮助。
有效输入默认退出 0。严格模式无告警或仅 WARNING 退出 0，有 CRITICAL 时仍向 stdout 输出完整报告并退出 2。输入或参数无效均退出 1，stdout 为空，错误写入 stderr。

```json
{
  "baseline": {
    "id": "v1", "joins": {},
    "numerator": {"agg": "COUNT", "grain": [], "filters": {"state": "paid"}},
    "denominator": {"agg": "count", "grain": ["user"], "filters": {}}
  },
  "candidate": {
    "id": "v2", "joins": {},
    "numerator": {"agg": "count", "grain": ["user"], "filters": {"state": "paid"}},
    "denominator": {"agg": "count", "grain": ["user"], "filters": {}}
  },
  "tolerance": "0.5",
  "rows": [
    {"id": "r1", "dashboard": "A", "dims": {"user": "u1", "state": "paid"}, "values": {}, "factors": {}},
    {"id": "r2", "dashboard": "A", "dims": {"user": "u1", "state": "paid"}, "values": {}, "factors": {}},
    {"id": "r3", "dashboard": "A", "dims": {"user": "u2", "state": "open"}, "values": {}, "factors": {}}
  ]
}
```

示例看板 A 的基准为 2/2，候选为 1/2，差值 -0.5 恰在容差内，仅有 NUMERATOR_CHANGE，严格退出 0。内置演示有两个看板，A 发生行放大，B 比值不变，严格退出 2。

## JSON 输入

UTF-8，可带 BOM。对象键不得重复，结构字段除注明可选外均必填，拒绝额外结构字段。标识、动态键和维度值为 1 至 80 位 Unicode 字母数字、下划线、点或连字符，区分大小写。键和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义解码后的控制字符。
数值接受 JSON 数字或普通十进制字符串，非负，整数部分 1 至 30 位，小数部分如有为 1 至 12 位。允许负零，禁止布尔、指数及非有限值。

- 根对象含 baseline、candidate（定义对象），rows（1 至 100000 行数组），可选 tolerance（绝对比值容差，默认 0）。
- 定义含 id（两版不同）、joins（最多 8 个关联名到基数的映射）、numerator 和 denominator（组件）。
- 组件含 grain（不重复的维度名数组）、filters（维度名到字符串值的映射，全部相等才命中）、agg（count 或 sum，忽略大小写）。仅 sum 必填并允许 field，指向 values 的键。
- 每行含 id（全局唯一）、dashboard（看板标识）、dims（维度名到字符串）、values（度量名到数值）、factors（关联名到倍数）。每行须提供两版引用的全部维度和度量，允许额外维度和度量。
- joins 从样例行向外声明。1:1、N:1 保持行数，1:N、N:N 为向多关联。factors 的键集必须恰为两版向多关联名的并集，各值为 1 至 1000000 的整数。同名关联共享倍数，每版只乘自身向多倍数。如 joins 为 `{"detail":"1:N"}` 且另一版无关联，每行可填 `"factors":{"detail":2}` 表示扩成两行。

## 复算规则和边界

按看板独立计算。粒度名和过滤键排序，聚合名转小写。先按组件过滤，grain 为空时按展开行 count 或 sum，非空时每个组合键只计一次或取一次相同度量再相加。无命中合计为 0。比值为分子除以分母，差值为候选减基准。Decimal 运算，比较前不舍入，展示比值和差值独立按 ROUND_HALF_UP 舍入至六位小数。

|条件|级别与代码|
|---|---|
|规范化分母组件不同，即使样例比值相同|CRITICAL DENOMINATOR_MISMATCH|
|分母组件相同且逐行计算，向多关联映射变化|CRITICAL DENOMINATOR_FANOUT|
|分子组件不同 / 关联声明不同|WARNING NUMERATOR_CHANGE / JOIN_CHANGE|
|每个向多声明，含倍数全为 1|WARNING FANOUT_RISK|
|过滤前展开行数大于原行数，即使粒度去重|CRITICAL ROW_MULTIPLICATION|
|同粒度 sum 值冲突 / 分母为零|CRITICAL GRAIN_CONFLICT / ZERO_DENOMINATOR|
|绝对差小于或等于容差|无差值告警|
|绝对差大于容差|CRITICAL DELTA_EXCEEDED|

## JSON 输出

- 根对象含 title、policy、disclaimer、tolerance、definitions、dashboards、alerts。前三项为标题、拟议标记和复核声明。definitions 含 baseline 和 candidate，结构同输入定义。
- dashboards 按 dashboard 升序排列。各对象含 dashboard、source_rows（原行数）、baseline、candidate、delta（有符号差值）。两版结果均含 expanded_rows（过滤前展开行数）、numerator、denominator、value（比值）。
- 所有输出数值均为无多余尾零的十进制字符串，零统一为 "0"。冲突组件为 null，组件冲突或零分母使对应 value 及该看板 delta 为 null，跳过差值判断。
- alerts 为数组，每项含 level、code、message（字符串）、dashboard、side（baseline 或 candidate），后两项不适用时为 null。空数组表示无预警。

## Markdown 输出

报告包含规范化定义、看板复算表和风险提示。基准行、候选行和风险提示中的看板标识均用行内代码显示，保留 `__A__` 等标识中的下划线。未指定看板时显示普通文本“全局”。涉及单个版本的提示在看板标识或“全局”后标明 `baseline` 或 `candidate`。无法计算的数值显示为“—”，差值仅在候选行显示。

## 资源索引

仅模拟独立的保行关联和相同副本，不推断实际基数、丢行、时间窗口或 SQL 语义。须预先对齐样例期间、单位及关联键。仅支持非负度量，比值可超过 1。

- `engine.py` 离线命令行引擎与内置演示
- `test_engine.py` 单元、文档样例和进程内 CLI 回归测试
- `SKILL.md` 输入输出契约与边界
