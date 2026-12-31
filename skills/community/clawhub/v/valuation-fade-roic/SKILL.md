---
name: valuation-fade-roic
display_name: "超额资本回报衰减估值"
version: "1.0.0"
description: "Discount annual excess profits as ROIC fades to the cost of capital."
description_zh: "按期初投入资本逐年折现超额利润，核对申报估值。"
---
# 超额资本回报衰减估值

适用于复核年度净投资计划、回报率收敛假设和估值差异。仅供辅助测算，不构成最终审计结论或投资建议。
参数和未确认限制均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录执行，Python 3.10+，仅需标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--format json|md` 默认 md。
演示含负超额利润和申报冲突，启用 `--strict-exit` 返回 2，否则返回 0。

以下为 input.json 的完整内容，UTF-8，可带 BOM。

```json
{
  "opening_capital": "100",
  "r": "0.20",
  "k": "0.10",
  "n": 2,
  "investments": [
    {"year": 1, "amount": 10},
    {"year": 2, "amount": -5}
  ],
  "declared_value": "113.64"
}
```

两年期初资本分别为 100、110，回报率为 0.20、0.15。超额利润为 10、5.50，
现值合计 13.64，估值 113.64，无预警，退出 0。

## 输入与边界

仅允许示例字段，仅 declared_value 可省略。拒绝重复键。数值可用 JSON 数或普通十进制字符串，
可带负号，整数部分必填，小数点后至少一位（若有小数点）。整数和小数各最多 32 位 ASCII 数字。
拒绝布尔、空值、指数、非有限数、空白及控制字符。负零按零处理。金额单位元，利率为小数。

|字段|规则|
|---|---|
|opening_capital|初始投入资本，负数无效，零及正数有效|
|r|初始年回报率，允许负数|
|k|年资本成本，低于或等于 -1 无效，大于 -1 有效|
|n|衰减年数，1 至 1000 的整数，接受等值小数|
|investments|恰好 n 个对象，year 为从 1 至 n 连续递增的唯一年度 ID，amount 为年末净投资|
|amount|正数追加，零不变，负数撤资。任一年末资本低于零无效，等于零有效|
|declared_value|可选申报估值，允许负值，仅用于按分核对|

## 计算与输出

令 C 为当年期初资本。对 t 从 1 至 n，回报率为 `k+(r-k)(n-t+1)/n`，
超额利润为 `C × (回报率-k)`，现值为 `超额利润/(1+k)^t`。
随后用 C 加当年净投资滚入下年。估值为初始资本加全部超额利润现值。
期后回报率等于 k，超额利润为零，不另加终值。末年投资仅影响期末资本及合法性。

JSON 输出为单个对象。金额均为两位小数字符串，年度回报率为十二位小数字符串，
使用 Decimal 和 ROUND_HALF_UP。汇总使用未按展示精度舍入的数据，分项展示值相加可能有尾差。

|字段|类型与含义|
|---|---|
|policy, disclaimer|字符串，拟议标记与辅助用途声明|
|opening_capital, r, k, n|初始金额、两项原始利率的十进制字符串、整数年数|
|years|年度对象数组，每项含整数 year、期初金额 opening_capital、回报率 return_rate、超额利润 excess_profit、现值 discounted_profit、净投资 investment、期末金额 closing_capital|
|total_discounted_profit, value|超额利润现值合计、模型估值|
|declared_value|申报金额，未提供为 null|
|alerts|数组，每项含字符串 level、code、message，无预警为空数组|

未舍入现值合计小于零时给出 WARNING / NEGATIVE_EXCESS，等于或大于零无此提示。
申报估值与模型估值分别舍入到分，低于或高于模型值均给出 CRITICAL / VALUE_CONFLICT，相等或未申报时无此冲突。
正常及仅 WARNING 返回 0。仅启用严格模式且存在 CRITICAL 时返回 2，仍输出报告。
参数、文件或数据无效时返回 1，错误写入标准错误。

## 资源索引

- `engine.py` 提供命令行、计算及中文 Markdown 报告。
- `test_engine.py` 包含公式、输入、文档示例及命令行回归测试。
