---
name: blend-assay-vertices
display_name: "三种原料配比与品位成本优化"
version: "1.0.0"
description: "Minimize continuous three-feed blend cost under stock and assay constraints by exact vertex comparison."
description_zh: "按三种原料的库存、品位和单价求指定总质量的最低成本配比，并识别无解条件。"
---
# 三种原料配比与品位成本优化

适用于三料连续配料比选、库存校核和目标品位试算。库存与品位限制均为**拟议 / PENDING_POLICY_PARAM**。
仅供配料测算辅助，不构成最终审核或投产指令。

## 使用示例

在技能目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 的 input.json。

```json
{
  "M": 100,
  "assay_min": "21",
  "assay_max": 25,
  "feeds": [
    {"id": "A", "assay": 10, "unit_cost": 200, "stock": 60},
    {"id": "B", "assay": 20, "unit_cost": 240, "stock": 50},
    {"id": "C", "assay": 40, "unit_cost": 400, "stock": 40}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例最优用量依次为 30、50、20，混合品位 21%，总成本 26000。
必须二选一使用 `--input <path.json>` 或 `--demo`。后者依次演示可行与无解。
`--format json|md` 默认 md。正常输出返回 0，指定 `--strict-exit` 且任一结果为 CRITICAL 返回 2。
参数或输入错误向标准错误流输出提示并返回 1。`-h` 或 `--help` 显示帮助。

## 输入与边界

顶层对象与每条原料记录均须字段齐全，拒绝额外、重复字段。数值接受普通十进制 JSON 数或字符串，
整数部分 1 至 36 位，可带 1 至 24 位小数。拒绝指数、布尔、非有限值、空白及正号，负零按零处理。

|字段或条件|规则|
|---|---|
|M|目标质量，大于 0，等于或小于 0 报错|
|assay_min、assay_max|百分数，0 ≤ 下限 ≤ 上限 ≤ 100，相等表示精确目标|
|feeds|恰好三个对象，顺序对应 x、y、z|
|feeds[].id|唯一非空可打印字符串，区分大小写，无首尾空格|
|feeds[].assay|百分数，含 0 和 100|
|feeds[].unit_cost、feeds[].stock|非负单位质量成本与可用质量，零合法，所有原料使用相同计量和货币单位|
|用量与品位|用量在零至库存之间，品位在闭区间内，等于边界可行，越界剔除|
|总库存低于 M|无解，等于或高于 M 仍须检查品位|

## 求解与输出

令 z = M − x − y。三种用量各自的上下界产生六条边界。设品位为 p、q、r，
另要求 M(assay_min − r) ≤ (p − r)x + (q − r)y ≤ M(assay_max − r)。
枚举八条边界的所有非平行线对，逐条检查全部不等式。可行域有界，线段和单点也参与求解。
用 Decimal 正分母交叉相乘比较，先最小化三项用量乘单价之和，再依次最小化 x、y。无可行顶点则无解。

JSON 顶层含 policy（拟议标记）、disclaimer（辅助声明）、results（输入文件一项，演示两项）。
所有数值输出为十进制字符串，去除无效尾零。Markdown 展示相同结论。

|位置|字段与含义|
|---|---|
|results[]|M、assay_min、assay_max 回显目标，status 为 OPTIMAL 或 CRITICAL，solution 为最优解对象或无解时的 null|
|solution|mix 为输入顺序的三条用量，denominator 为公共正分母，assay 为混合品位百分数，total_cost 为总成本|
|mix[]|id 为原料标识，mass 为显示质量，numerator 为精确质量的分子|

mass、assay、total_cost 各自以 ROUND_HALF_UP 保留最多 24 位小数。显示用量相加可能有尾差，
精确用量为 numerator / denominator。模型假定线性混合、质量守恒，不考虑损耗、整批限制或检测误差。

## 资源索引

- `engine.py` 提供输入校验、顶点求解和双格式报告。
- `test_engine.py` 覆盖算法边界、示例和命令行退出码。
