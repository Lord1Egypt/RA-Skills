---
name: press-brake-tonnage
display_name: "折弯机模具线载荷核算"
version: "1.0.0"
description: "Compute line load and total force for independent bends and check tooling and press limits."
description_zh: "按材料系数、板厚、模口和受力长度核算载荷，分别检查模具和整机限值。"
---
# 折弯机模具线载荷核算

适用于选模、换料或调整折弯长度时的初步复核。所有限值均为拟议 / PENDING_POLICY_PARAM。
仅作辅助核算，须人工复核，不构成最终审核或开机许可。

## 使用示例

在本技能目录使用 Python 3.10+。将下列内容保存为 UTF-8 文件 input.json。

```json
{
  "bends": [
    {
      "id": "A",
      "factor_kn_mm2": "0.6",
      "thickness_mm": 4,
      "opening_mm": 32,
      "bend_length_mm": 800,
      "tool_length_mm": 1000,
      "tool_limit_kn_mm": "0.4",
      "press_limit_kn": 400
    }
  ]
}
```

```sh
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件的线载荷为 0.3 kN/mm，总力为 240 kN，状态 OK。内置演示另含两项超载及零开口、超长情形。

- --demo 和 --input 路径必选其一。--format 取 json（默认）或 md。-h 或 --help 显示帮助。
- 正常输出返回 0。加 --strict-exit 后，存在 CRITICAL 返回 2。参数或输入错误返回 1，错误写入标准错误流。

## JSON 输入

顶层仅含非空数组 bends。各项为独立工况，以下字段全部必填。拒绝多余字段、重复键及重复编号。

|字段|含义与单位|
|---|---|
|id|区分大小写的字符串，1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、下划线或短横线|
|factor_kn_mm2|材料系数 kN/mm²|
|thickness_mm|板厚 mm|
|opening_mm|模口宽度 mm|
|bend_length_mm|折弯实际受力长度 mm|
|tool_length_mm|模具可用长度 mm|
|tool_limit_kn_mm|模具局部线载荷上限 kN/mm|
|press_limit_kn|整机总力上限 kN|

除编号外只接受普通十进制 JSON 数或同格式字符串，整数部分最多 30 位，小数最多 18 位。
禁止前导多余零、正号、空白、指数、非有限值和布尔值。负零归零。仅模口可为零，其余须为正。

## 判定与边界

线载荷 = 材料系数 × 板厚² ÷ 模口宽度。总力 = 线载荷 × 实际受力长度。
正开口时用交叉相乘独立判限，超长仍按输入全长试算。按表中顺序列出所有命中代码。

|比较项|小于|等于|大于|
|---|---|---|---|
|模口与零|输入无效|ZERO_OPENING，跳过两项载荷判定|计算载荷|
|受力长度与可用长度|通过|通过|EXCESS_ENGAGEMENT|
|线载荷与模具上限|通过|通过|TOOL_OVERLOAD|
|总力与整机上限|通过|通过|PRESS_OVERLOAD|

## JSON 输出

- title 为技能标题，policy 为上述拟议标记，disclaimer 为辅助核算声明，status 为整体状态，results 为输入顺序的数组。
- 每项含 id、inputs（上述七个数值字段的规范化十进制字符串）、line_force_kn_mm、total_force_kn、status 和 codes（上表代码字符串数组，无风险为空数组）。
- 两项载荷均为十进制字符串，按 ROUND_HALF_UP 保留至多六位小数，去掉无意义尾零。零开口时两者均为 null。显示舍入不影响判限。
- 任一代码使该项及整体 status 为 CRITICAL，否则为 OK。Markdown 展示分项对比和风险提示。

## 局限与资源

不自动换算单位或合并同时受力的多段工况。未模拟偏载、挠度及模具分段差异。材料系数、额定能力和适用工况须由人工核实。

## 资源索引

- engine.py 提供命令行和内置演示。
- test_engine.py 提供边界、输入和命令行测试。
