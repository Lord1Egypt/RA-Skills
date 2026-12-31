---
name: tax-credit-imputation
display_name: "股息抵免账户分配核算"
version: "1.0.0"
description: "Track deposits, attached credits, grossed dividends and the first deficit in one account."
description_zh: "按时间核算缴税入账、股息附加抵免及还原股息，定位首次赤字。"
---
# 股息抵免账户分配核算

适用于单账户、同币种、同一税率的逐笔试算。税率、附加比例与赤字判定口径均为拟议 / PENDING_POLICY_PARAM。
仅供辅助核算，不构成最终审计结论或税务意见。工具不确认缴税资格、税法适用性或实际申报结果。

## 使用示例

在技能目录使用 Python 3.10+。以下 JSON 可保存为 UTF-8 的 input.json。

```json
{
  "opening_balance": "10",
  "r": 0.25,
  "events": [
    {"id":"T1","timestamp":"2026-01-01T09:00:00","type":"deposit","amount":10},
    {"id":"D1","timestamp":"2026-01-02T09:00:00","type":"dividend","amount":120,"attachment_fraction":"0.5"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件的全额抵免为 40.00，实际抵免为 20.00，还原股息为 140.00，期末余额为 0.00，状态 OK。
内置演示另用一组数据，D2 首次缺口 10.00，补缴后期末 5.00，状态 CRITICAL。

必须指定 --demo 或 --input 文件路径，二选一。--format 可选 json 或 md，默认 md。
正常输出返回 0，启用 --strict-exit 且出现 CRITICAL 返回 2。参数或输入错误写入标准错误并返回 1。
-h 或 --help 显示帮助。

## JSON 输入

根对象与各流水只接受下列必填字段，禁止重复键。数值可用普通十进制 JSON 数字或字符串，
整数和小数部分各最多 36 位，禁止指数、布尔值、非有限数及数字字符串内的空白。负零按零处理。

|字段|约束|
|---|---|
|opening_balance|非负期初抵免余额|
|r|税率，0 ≤ r < 1|
|events|非空流水数组|
|events[].id|区分大小写且全局唯一，1 至 64 个 ASCII 字母、数字、下划线、短横线或汉字 U+4E00 至 U+9FFF|
|events[].timestamp|同一时区的有效本地时间 YYYY-MM-DDTHH:MM:SS，严格递增，同秒冲突拒绝|
|events[].type|deposit 为缴税入账，dividend 为股息分配|
|events[].amount|正数，分别表示入账抵免额或现金股息|
|events[].attachment_fraction|仅 dividend 必填，deposit 禁填，范围 [0,1]|

## 核算规则与边界

缴税入账增加余额。股息全额抵免 = 现金股息 × r ÷ (1 − r)，实际抵免 = 全额抵免 × 附加比例。
还原股息 = 现金股息 + 实际抵免。按实际抵免全额扣账，允许余额为负，继续处理后续流水。
使用 Decimal 公共分母累计，仅展示金额时按 ROUND_HALF_UP 保留两位，显示值相加可能有尾差。

|条件|处理|
|---|---|
|r = 0 或附加比例 = 0|实际抵免为零|
|附加比例 = 1|扣减全额抵免|
|余额 > 0 或 = 0|该笔无赤字|
|余额 < 0|该笔有赤字，即使缺口显示 0.00 也记录，后续补缴不消除历史告警|
|税率或比例越界、流水顺序冲突|输入无效，停止核算|

## JSON 输出

- 根对象含 title、policy、disclaimer 三个文本字段，另含 r、opening_balance、closing_balance、status、first_deficit、events。
- 金额为两位小数字符串，r 和 attachment_fraction 为去除小数末尾零的十进制字符串。
- status 为 OK 或 CRITICAL。first_deficit 无赤字时为 null，否则为含 id、timestamp 和正向缺口 shortfall 的对象。
- events 数组按输入顺序返回 id、timestamp、type、amount、扣账或入账后的 balance 及布尔值 in_deficit。
  股息行另含 attachment_fraction、全额抵免 full_credit、实际抵免 attached_credit、还原股息 grossed_dividend。

## 资源索引

- engine.py 提供命令行、脱敏演示和报告。
- test_engine.py 提供标准库 unittest 回归测试。
