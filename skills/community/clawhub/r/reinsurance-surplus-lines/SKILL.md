---
name: reinsurance-surplus-lines
display_name: "溢额分保自留份额核算"
version: "1.0.0"
description: "Allocate insured sum, premium and covered loss across retention, treaty and facultative portions."
description_zh: "复核自留额、溢额合约容量及待临分余额，按保额比例分摊保费和责任内损失。"
---
# 溢额分保自留份额核算

适用于单风险合约试算与批量复核。合约参数与预警规则均为拟议 / PENDING_POLICY_PARAM。
仅作辅助核算，不构成最终审计结论或承保、赔付确认。待临分余额不代表已落实临分。
按单次责任内损失测算，不处理累计赔款、免赔额、手续费或多层合约。

## 使用示例

在仓库根目录运行，以下示例输入文件名为 case.json。

```json
{
  "id": "A",
  "insured_sum": "5000000",
  "retained_line": 1000000,
  "treaty_lines": 3.00,
  "premium": 50000,
  "covered_loss": 125000
}
```

```text
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例 A 的自留、合约分出、待临分比例依次为 20.00%、60.00%、20.00%。
对应保费为 10000.00、30000.00、10000.00 元，损失为 25000.00、75000.00、25000.00 元。

--demo 与 --input 路径必选其一。--format 可选 json（默认）或 md。
-h 或 --help 显示帮助。无严重预警返回 0，输入或命令错误返回 1。
有 CRITICAL 时仅在 --strict-exit 下返回 2，否则返回 0。演示含正常、小数线数及零保额三笔。

## JSON 输入

UTF-8（允许 BOM）。根为单笔对象或仅含 cases 键的对象，cases 为非空记录数组。
单笔 id 可省略，默认为 single。批量每笔必填唯一 id，区分大小写。
id 为 1 至 64 个字符，以英文字母开头，后续仅限英文字母、数字、连字符。
拒绝重复键、多余字段、缺项及非法类型。任一输入错误均停止整批。

|必填数值字段|含义|范围|
|---|---|---|
|insured_sum|保额 S|≥ 0|
|retained_line|自留线 L|> 0|
|treaty_lines|合约线数 N|≥ 0|
|premium|保费|≥ 0|
|covered_loss|责任内损失|≥ 0|

金额单位为元。接受普通十进制 JSON 数或数字字符串，整数部分 1 至 30 位，
小数部分可省略或为 1 至 12 位，均为 ASCII 数字。负零归零。
拒绝布尔值、指数、非有限数、空白及控制字符。

## 规则与边界

容量为 L × N。自留为 min(S, L)，合约分出为 min(S − 自留, 容量)，其余待临分。

|条件|处理|
|---|---|
|S = 0|CRITICAL / ZERO_INSURED_SUM，优先暂停该笔分摊|
|S > 0 且损失 > S|CRITICAL / LOSS_EXCEEDS_SUM，暂停该笔分摊|
|N 有非零小数部分|WARNING / FRACTIONAL_LINES，按原值计算，可与严重预警并存|
|0 < S ≤ L|全部自留|
|L < S ≤ L + L × N|超出自留部分全部合约分出|
|S > L + L × N|超出两者之和的部分待临分|
|N = 0|合约容量为零|

各份保费和损失均按原始总额 × 该份保额 ÷ S 计算。仅输出时用 ROUND_HALF_UP
独立保留两位小数，比例显示合计可能偏离 100%。尾差单列，不强制调整份额。
极小正数可能显示为 0.00，边界判断以原值为准。

## JSON 输出

根对象含 title（标题）、policy（拟议标记）、disclaimer（辅助声明）和 results（输入顺序数组）。
每项含 id、上述五个数值字段、capacity（容量）和以下字段。
金额与百分数均为两位小数字符串，treaty_lines 为去除小数末尾零的十进制字符串。

- portions 含 retained、ceded、facultative，各含 insured_sum、share_pct（百分数）、premium、covered_loss。
- rounding_delta 含 insured_sum、premium、covered_loss，各为显示总额减三份显示值之和。
- alerts 为数组，每项含 level、code、message 三个字符串，无预警时为空数组。
- 暂停分摊时 portions 和 rounding_delta 均为 null，其他记录照常处理。

## 资源索引

- engine.py 提供命令行、核算规则与中文报告。
- test_engine.py 提供标准库单元测试和 CLI 验证。
