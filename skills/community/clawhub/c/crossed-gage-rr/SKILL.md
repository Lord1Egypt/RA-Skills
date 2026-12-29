---
name: crossed-gage-rr
display_name: "交叉量具重复性与再现性分析"
version: "1.0.0"
description: "Estimate crossed gage R&R from balanced two-way ANOVA with replicated readings."
description_zh: "对平衡交叉测量数据计算双因素均方、方差分量及量具标准差占比，仅供辅助复核。"
---
# 交叉量具重复性与再现性分析

适用于所有操作员都测量全部零件、每格重复次数相同的研究。仅作辅助分析，不构成最终审核或验收结论。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。

~~~bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
~~~

`--demo` 与 `--input <路径>` 必选其一。输入为 UTF-8 JSON，可带 BOM，路径 `-` 表示标准输入。
`--format` 可选 `json`（默认）或 `md`。正常输出返回 0，启用 `--strict-exit` 时 CRITICAL 返回 2。
无效参数或输入返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

示例 sample.json 使用模拟读数。

~~~json
{
  "parts": ["P1", "P2"],
  "operators": ["A", "B"],
  "r": 2,
  "measurements": [
    [[0, 0], [3, 3]],
    [[4, 4], [7, 7]]
  ],
  "warn_pct": 10,
  "critical_pct": 30
}
~~~

此例 E、I 均为 0，O 为 18，P 为 32。量具方差 4.5，总方差 12.5，占比 60.000000%，等级 CRITICAL，严格退出码 2。

## 输入约定

只接受以上字段，禁止重复键。末两项可选，其余必填。

- `parts`、`operators` 分别为按行、按列排序的字符串 ID 数组，每组至少两个，组内精确去重。拒绝空串、首尾空白、C0、DEL、C1、行段分隔符和孤立代理码。
- `r` 为至少 2 的整数值。`measurements` 按零件、操作员、重复次序组成三维数组，每格恰有 r 个同单位读数。允许有符号偏差，不补缺格。
- 数值可用 JSON 数字或同形字符串，整数部分 1 至 30 位，无多余前导零，小数部分可选 1 至 18 位。只用 ASCII 数字，可带前置负号，负零归零。拒绝布尔值、指数、非有限值与空白。
- 阈值均为**拟议 / PENDING_POLICY_PARAM**，默认 `warn_pct` 为 10、`critical_pct` 为 30。要求 0 < warn_pct < critical_pct ≤ 100。

## 计算与边界

设 p 为零件数，o 为操作员数，m 为总均值，a、b、c 分别为行、列、格均值。各项按对应维度求和。

|均方|计算式|
|---|---|
|误差 E|Σ(读数−c)² / [po(r−1)]|
|交互 I|rΣ(c−a−b+m)² / [(p−1)(o−1)]|
|操作员 O|prΣ(b−m)² / (o−1)|
|零件 P|orΣ(a−m)² / (p−1)|

量具方差 G = E + max(0,I−E)/r + max(0,O−I)/(rp)。
总方差 T = G + max(0,P−I)/(ro)。T 为零时拒绝计算。占比 q = 100√(G/T)，按平方交叉相乘判级，不用显示舍入值。

|条件|level|严格退出码|
|---|---|---|
|q < warn_pct|OK|0|
|warn_pct ≤ q < critical_pct|WARNING|0|
|critical_pct ≤ q|CRITICAL|2|

## 输出字段

- `parts`、`operators`、`r` 为整数计数。
- `mean_squares` 对象含 `E`、`I`、`O`、`P`。
- `variance` 对象含 `error`、`interaction`、`operator`、`part`、`gage`、`total`，分别为重复误差、交互、操作员、零件、G、T。
- `grr_pct` 为六位小数百分数，`warn_pct`、`critical_pct` 为生效阈值。除计数外所有数值为十进制字符串。均方和方差按小数点后 12 位或 12 位有效数字中较精细者 ROUND_HALF_UP，去小数尾零。
- `level` 为上表等级，`policy` 为“拟议 / PENDING_POLICY_PARAM”，`disclaimer` 为辅助用途声明。Markdown 展示同一分析结果。

不处理嵌套设计、不平衡样本或公差占比，不检验测量独立性、稳定性或校准状态。

## 资源索引

- `engine.py` 命令行入口及内置演示
- `test_engine.py` 计算、输入和命令行回归测试
