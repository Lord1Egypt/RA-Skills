---
name: credit-altman-z
display_name: "企业财务困境五因子测算"
version: "1.0.0"
description: "Compare two weighted Z-scores, attribute changes and flag threshold crossings."
description_zh: "用两期财务数据测算五因子得分，拆分贡献变化并提示跨档。"
---
# 企业财务困境五因子测算

用于财务初筛、授信复核前的趋势分析。仅作辅助测算，不构成最终审计结论或授信建议。
不验证报表真实性、模型行业适用性或数据可比性，不推断违约概率。

## 使用示例

在仓库根目录运行，要求 Python 3.10+，仅使用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

必选且互斥的来源为 `--demo` 或 `--input <路径>`。可选 `--format json|md`，默认 md。
有效输入默认返回 0。指定 `--strict-exit` 时，前期或本期任一期为 CRITICAL 即返回 2，
两期均为 WARNING 或 OK 时返回 0。两种格式均输出完整报告。
无效参数或输入返回 1，错误写入标准错误。`-h` 或 `--help` 查看帮助。

以下为 input.json，与演示采用相同数据，显式给出默认阈值。

```json
{
  "bands": {"lower": "1.81", "upper": "2.99"},
  "periods": [
    {"id": "2024-12-31", "working_capital": 250, "retained_earnings": 200,
     "ebit": 100, "equity_value": 800, "sales": 1200, "assets": 1000, "liabilities": 400},
    {"id": "2025-12-31", "working_capital": -50, "retained_earnings": 50,
     "ebit": -20, "equity_value": 300, "sales": 800, "assets": 1000, "liabilities": 600}
  ]
}
```

示例从 3.31（OK）降至 1.044（CRITICAL），变化 -2.266，依次下穿 upper、lower。

## 输入与计算

UTF-8 JSON 对象，可带 BOM。禁止重复键和额外字段。必填 periods 数组恰好两项，
各项均须包含唯一且严格递增的有效期末日期 id（YYYY-MM-DD 字符串）及下列七个金额。
两期统一币种、单位及会计口径。assets 为总资产，liabilities 为总负债，均须大于零。
金额和阈值接受普通十进制数或数字字符串，整数部分 1 至 30 位，可带负号和 1 至 12 位小数。
字段名和字符串值禁止空白及控制字符（包括 C0、DEL、C1）。JSON 结构间允许标准空白。
金额和阈值禁止布尔值、非有限数及科学计数法（含 JSON 数值和字符串）。负零按零处理。

|分子字段|含义|允许负数|分母|权重|
|---|---|---|---|---:|
|working_capital|营运资本|是|assets|1.2|
|retained_earnings|留存收益|是|assets|1.4|
|ebit|息税前利润|是|assets|3.3|
|equity_value|权益市值|否|liabilities|0.6|
|sales|销售收入|否|assets|1|

比率为分子除以分母，贡献为比率乘权重，Z 为五项贡献之和。变化均为本期减前期。
可选对象 bands 若给出须同时包含 lower 和 upper，且 lower < upper。
默认 lower 为 1.81，upper 为 2.99。默认及自定义阈值均为**拟议 / PENDING_POLICY_PARAM**。

|各期未舍入 Z|该期档位|
|---|---|
|Z < lower|CRITICAL|
|lower ≤ Z < upper|WARNING|
|Z ≥ upper|OK|

## JSON 输出

|字段|类型与含义|
|---|---|
|title / policy / disclaimer|字符串，标题、阈值标记、辅助工具声明|
|bands|对象，lower、upper 为未舍入且去除多余尾零的十进制字符串|
|periods|按输入顺序的两个对象，每项含 id、score、band、factors|
|periods[].id / score / band|日期字符串、得分字符串、档位字符串|
|periods[].factors|以上表五个分子字段为键，各值为含 ratio 比率和 contribution 贡献的对象|
|score_delta / factor_deltas|总分变化字符串、以五个分子字段为键的贡献变化对象|
|band_crossed / crossed_limits|跨档布尔值、按跨越顺序排列的阈值名数组（lower 或 upper），未跨档为空数组|
|level|本期档位字符串。即使本期恢复为 OK，前期为 CRITICAL 时严格模式仍返回 2|

比率、贡献、得分及变化均从未舍入值独立按 ROUND_HALF_UP 保留最多六位小数，
用无多余尾零的十进制字符串表示，逐项相加可能有尾差。跨档仅比较两个期末。

## 资源索引

- `engine.py` 提供命令行、内置示例与中文报告。
- `test_engine.py` 覆盖计算边界、输入校验和命令行行为。
