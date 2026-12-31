---
name: battery-rainflow
display_name: "电池循环雨流深度分箱"
version: "1.0.0"
description: "Count rainflow cycles from ordered charge percentages and normalize depth throughput."
description_zh: "对按时间排列的电池荷电状态读数做雨流计数、深度分箱与参考深度折算。"
---
# 电池循环雨流深度分箱

适用于复核单段电池 SOC 记录。分箱边界、等级、参考深度及演示配置均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助工具，不构成最终审计结论或电池寿命评估。未考虑温度、容量、采样间隔或衰减模型。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "soc_pct": [0, 60, 60, 40, 70],
  "reference_depth": "80",
  "bins": [
    {"id": "浅", "lower": 0, "upper": 30, "level": "OK"},
    {"id": "中", "lower": 30, "upper": 80, "level": "WARNING"},
    {"id": "深", "lower": 80, "upper": 100, "level": "CRITICAL"}
  ]
}
```

示例计入深度 20 的整循环和深度 70 的半循环，吞吐量 55，归一化循环数 0.6875，仅中箱触发 WARNING，退出 0。
内置演示另含深箱命中，严格模式退出 2。

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0，指定 `--strict-exit` 且出现 CRITICAL 时退出 2。参数或输入无效时退出 1，错误写入标准错误。

## JSON 输入

对象字段均必填，拒绝重复键和多余字段。字段名和字符串值均不得含控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义后解码得到的控制字符。
数值可用 JSON 数字或十进制字符串，限 ASCII 数字、可选前导负号和可选小数部分，最多 12 位小数。两种写法均拒绝科学计数法。拒绝数值字符串中的空白、布尔值和非有限值。负零归零。

|字段|规则|
|---|---|
|soc_pct|数组，至少两个 0 至 100 的电量百分数。数组顺序即采样顺序，不接收时间戳，调用方须保证时序|
|reference_depth|参考深度，单位为百分点，范围 (0,100]|
|bins|非空分箱对象数组，按深度从 0 到 100 连续覆盖|
|bins[].id|唯一字符串，1 至 64 个字符，限英文字母、数字、下划线、连字符和 U+4E00 至 U+9FFF 汉字，区分大小写|
|bins[].lower、upper|下界和上界，0 ≤ lower < upper ≤ 100，重叠、空隙或逆序均拒绝|
|bins[].level|OK、WARNING 或 CRITICAL，逐箱显式指定|

## 计数和边界

连续相等读数合并，保留首尾和方向反转点。恒定序列仅保留一个点，计数为零。
依次压栈，对栈尾三点 A、B、C 取旧幅 Y = |B−A|，新幅 X = |C−B|。每次移除后继续检查栈尾。

|条件|操作|
|---|---|
|X < Y|等待下一点|
|X = Y 或 X > Y，栈仅三点|记 Y 半循环，移除 A|
|X ≥ Y，栈超过三点|记 Y 整循环，移除 A、B|
|序列结束|剩余相邻点各计半循环，不拼接首尾|
|深度恰等于公共边界|归入右箱，最后一箱包含 100|
|箱内至少一个整循环或半循环|按该箱等级提示一次，OK 不提示|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议标记、辅助工具声明。返回 `reference_depth` 和含端点的 `reversals` 数组。
- `bins` 按输入顺序返回 id、lower、upper、level 和下表统计字段。`totals` 仅包含下表字段。
- `alerts` 按箱顺序返回对象数组，每项含 `level` 和 `bin_id`。无提示时为空数组。

|统计字段|含义|
|---|---|
|full_cycles|整循环个数|
|half_cycles|边缘及残余半循环段数|
|cycles|整循环个数加半循环段数的一半|
|throughput|各段深度乘以权重后求和，整循环权重 1，半循环权重 0.5，单位为百分点|
|normalized_cycles|吞吐量除以参考深度，总计独立折算|

所有输出数值均为普通十进制字符串，去除小数末尾多余的零。仅归一化结果按 ROUND_HALF_UP 保留至多六位小数，分箱显示值相加可能与总计存在尾差。

## Markdown 输出

报告列出参考深度、端点与反转点、深度分箱表、合计和提示。分箱表和提示均用行内代码显示分箱 ID，保留 `A`、`_A_`、`__A__` 等标识的区别。JSON 中的 `id` 和 `bin_id` 保留原值。

## 资源索引

- `engine.py` 提供命令行、演示、校验、计数及报告。
- `test_engine.py` 提供标准库 unittest 测试及文档示例核验。
