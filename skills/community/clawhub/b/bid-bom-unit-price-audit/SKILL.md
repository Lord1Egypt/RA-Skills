---
name: 28_bid_bom_unit_price_audit
display_name: 招投标分项报价表（BOM）单价数量复算、总分项双限价与不平衡报价偏离审计器
version: "1.0.0"
description: "Audit bid BOM arithmetic, budget and item ceilings, and benchmark price deviations offline."
description_zh: "逐行复算含税金额，核对总价与分项限价，提示异常单价和双向偏离。"
examples_zh:
  - "核对报价表逐行含税金额与申报总价是否一致"
  - "检查预算、分项单价上限及行金额上限"
  - "按基准价筛查不平衡报价"
---

# 招投标分项报价表（BOM）单价数量复算、总分项双限价与不平衡报价偏离审计器

适用于投标前自查、清标复算和异常报价复核。本工具仅辅助复核，不构成最终审计结论，请按招标文件人工核验。偏离阈值及风险分级均为**拟议 / PENDING_POLICY_PARAM**。不推定废标，不核实基准价来源、税率适用性或项目条款。

## 使用

在仓库根目录用 Python 3.10+ 执行。仅依赖标准库，离线读取 UTF-8 JSON（可带 BOM），报告写入标准输出。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input quote.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 json。`-h` 或 `--help` 显示帮助。输入或参数无效时返回 1，错误写入标准错误。有效报告默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无预警返回 0。上述演示命令依次返回 2、0。

## 输入示例

将下列内容作为 quote.json。复算合计应为 226.00，偏离为 0.000000%，无预警，严格模式返回 0。

```json
{
  "grand_total": "226.00",
  "total_budget_cap": "250.00",
  "deviation_threshold_pct": "20",
  "items": [
    {
      "item_id": "组件A",
      "qty": 2,
      "unit_price": "100",
      "tax_rate": 0.13,
      "line_total": "226.00",
      "benchmark_price": "100",
      "item_cap": {"unit_price": "100", "line_total": "226.00"}
    }
  ]
}
```

## 输入字段

拒绝重复键、未知字段、缺失必填字段和 null。数值可用 JSON 数字或十进制字符串，限普通十进制写法，整数部分必填，最多 35 个数字字符，不接受正号、空白、指数、布尔值、NaN 或无穷。负零按零处理。金额单位统一为元。下表的位数指绝对值的整数位和小数位上限。

|位置|字段|约束|
|---|---|---|
|根对象|grand_total|申报含税总价，35 位整数、2 位小数，可带负号|
|根对象|total_budget_cap|含税总预算上限，非负，35 位整数、2 位小数|
|根对象|deviation_threshold_pct|可选，百分数 0 至 100，最多 6 位小数，默认 20（拟议 / PENDING_POLICY_PARAM）|
|根对象|items|1 至 10000 个分项对象组成的数组|
|分项|item_id|全表唯一字符串，区分大小写，1 至 64 个字符，仅 ASCII 字母、数字、下划线、连字符及 U+4E00 至 U+9FFF 汉字|
|分项|qty|数量，严格为正，15 位整数、6 位小数|
|分项|unit_price|税前单价，15 位整数、6 位小数，可带负号|
|分项|tax_rate|可选，税率比例 0 至 1，最多 6 位小数，默认 0，0.13 表示 13%|
|分项|line_total|申报含税行金额，35 位整数、2 位小数，可带负号|
|分项|benchmark_price|同口径税前基准单价，严格为正，15 位整数、6 位小数|
|分项|item_cap|对象，以下两种非负限价至少填一种，同时提供则都检查|
|item_cap|unit_price|税前单价上限，15 位整数、6 位小数|
|item_cap|line_total|含税行金额上限，35 位整数、2 位小数|

## 复算规则与边界

使用 Decimal 和 ROUND_HALF_UP。逐行计算 `qty × unit_price × (1 + tax_rate)`，只在行末舍入到分，再累加各行。申报金额保留原值参与比较。允许负申报额以保留负单价复核证据。已含税单价应统一基准和单价限价口径，税率填 0，避免重复计税。

|比较左侧|右侧|小于|等于|大于|触发代码|
|---|---|---|---|---|---|
|申报行金额|复算行金额|严重|通过|严重|LINE_MISMATCH|
|申报总价|申报行合计、复算合计分别比较|严重|通过|严重|GRAND_MISMATCH|
|税前单价|单价上限|通过|通过|严重|UNIT_CAP|
|申报与复算行金额的较大值|行金额上限|通过|通过|严重|LINE_CAP|
|申报总价、申报行合计、复算合计的最大值|总预算上限|通过|通过|严重|TOTAL_CAP|
|税前单价|0|严重|严重|通过|NONPOSITIVE_PRICE|
|偏离百分数绝对值|偏离阈值（拟议 / PENDING_POLICY_PARAM）|通过|通过|警告|DEVIATION|

严重为 CRITICAL，警告为 WARNING。各规则独立触发，每行每项规则最多一条，全表规则各最多一条。偏离百分数为 `(单价 − 基准价) × 100 ÷ 基准价`，用交叉相乘判断是否越界，显示值舍入至小数点后六位，临界值请以原始单价和基准价复核。仅检查所给结构化数据，不解析文本或时间序列。

## 报告字段

JSON 顶层为对象，所有数值输出为定点十进制字符串，行金额、总额及对应上限固定两位小数。Markdown 按总价复核、分项复算、风险提示展示，未给出的分项限价显示为破折号。

|位置|字段|内容|
|---|---|---|
|根对象|policy、disclaimer|拟议 / PENDING_POLICY_PARAM 标识及辅助复核声明，均为字符串|
|根对象|deviation_threshold_pct、grand_total、total_budget_cap|生效偏离阈值、申报总价、预算上限|
|根对象|reported_lines_total、computed_grand_total|申报行合计、逐行复算合计|
|根对象|items|按输入顺序排列的分项数组|
|分项|item_id、qty、unit_price、tax_rate、line_total、benchmark_price、item_cap|输入字段，补齐默认税率，item_cap 仅保留已提供的 unit_price 或 line_total 或两者|
|分项|computed_line_total、deviation_pct|复算含税行金额、带方向的偏离百分数（不含百分号）|
|根对象|alerts|先按行再按全表列出的风险数组，无风险为空数组|
|风险对象|level、code、item_id、message|级别字符串、上表代码字符串、分项标识字符串（全表为 null）、中文提示字符串|
