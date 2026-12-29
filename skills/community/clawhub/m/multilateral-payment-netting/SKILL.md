---
name: multilateral-payment-netting
display_name: "集团多边净额清算与划款编排"
version: "1.0.0"
description: "Net obligations by value date and currency and propose deterministic transfers in minor units."
description_zh: "按起息日与币种计算参与方净额、拟议划款顺序和减少的现金划付额。"
---
# 集团多边净额清算与划款编排

适用于集团内部多方应收应付核对、资金计划编排及单笔限额试算。
仅为辅助工具，不构成最终审计结论或付款授权，不执行划款。

## 使用示例

在仓库根目录使用 Python 3.10+，无需安装依赖。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--input` 与 `--demo` 必选其一。可选 `--format json|md`，默认 json。
有效输入默认退出 0。启用 `--strict-exit` 后任一 CRITICAL 返回 2，仍输出完整报告。
输入或参数错误返回 1，错误写入标准错误，标准输出为空。演示严格模式返回 2。

```json
{
  "parties": ["A", "B", "C"],
  "limits_minor": {"CNY": "600"},
  "obligations": [
    {"id":"O1","payer":"A","payee":"B","currency":"CNY","value_date":"2026-06-01","amount_minor":900},
    {"id":"O2","payer":"B","payee":"C","currency":"CNY","value_date":"2026-06-01","amount_minor":"600.00"}
  ]
}
```

示例净额 A −900、B 300、C 600。A 先付 C 600（WARNING），再付 B 300（OK）。
原始应付 1500，拟划款 900，减少 600，严格模式退出 0。

## JSON 输入

UTF-8 对象，可带 BOM。禁止重复键、额外字段和缺失必填字段。
字段名和字符串值均禁止 C0（U+0000–U+001F）、DEL 和 C1（U+007F–U+009F）控制字符，包括转义后解码出的控制字符。

|字段|约束|
|---|---|
|parties|非空参与方 ID 字符串数组，组内及跨组共用，禁止重复|
|obligations|非空义务对象数组，输入顺序不限|
|limits_minor|唯一可选字段，币种到非负整数单笔上限的对象，默认空对象|
|obligations[].id|全批次唯一的义务 ID，与参与方 ID 分属不同命名空间|
|obligations[].payer、payee|两个不同的已登记参与方 ID，依次为付款方、收款方|
|obligations[].currency|与上限键相同，三位 ASCII 大写字母，仅校验格式|
|obligations[].value_date|有效公历日期字符串 YYYY-MM-DD|
|obligations[].amount_minor|正整数，采用该币种最小单位|

ID 区分大小写，仅接受非空 Unicode 字母数字、下划线、点及短横线组合。
金额与上限可用 JSON 数字或十进制字符串，字符串格式为 `-?[0-9]+(\.[0-9]+)?`。
仅允许数值为整数，负零按零处理。拒绝布尔值、非有限值和空白字符串。JSON 数字和金额、上限字符串均禁用科学计数法（e/E）。
按 Decimal 和 ROUND_HALF_UP 处理，非整数不会舍入放行。

## 确定性规则与边界

以下均为引擎的数值范围，按整数部分计位，忽略前导零和全零小数部分。

|校验对象|允许范围（含端点，单位为币种最小单位）|
|---|---|
|每笔 amount_minor|1 至 10^1000000 − 1（最多 1000000 位）|
|每个 limits_minor 上限（含未使用币种）|0 至 10^1000000 − 1|
|每个起息日与币种分组的 gross_minor|1 至 10^1000000 − 1，按抵销前的单边合计校验|

任一项越界会拒绝整批输入，返回 1 并在标准错误中标明对应字段。各组独立计限。
每组净额的绝对值、单笔划款、拟划款合计和减少的划付额均不超过本组原始应付合计。

按日期再按币种升序独立清算。参与方净额为应收减应付。
每轮取欠款最大方与待收最大方，按较小额划款，余额重新排序。
两侧同额均按 ID 的 Unicode 码点字典序升序取首位。零净额无需划款。
所有上限均为**拟议 / PENDING_POLICY_PARAM**，按拟划款单笔比较，不拆单。

|单笔金额与本币种上限|level|仅有此级别时严格退出码|
|---|---|---|
|未配置或小于|OK|0|
|等于|WARNING|0|
|大于|CRITICAL|2|

## JSON 输出

所有金额输出为无小数位的十进制字符串。

|层级|字段与含义|
|---|---|
|根对象|title 标题、disclaimer 辅助声明、policy 拟议标记、limits_minor 规范化上限对象、groups 分组数组|
|groups[]|value_date、currency、net_minor（本组涉及的参与方 ID 到有符号净额的对象，含零）、transfers 拟划款数组|
|groups[] 金额|gross_minor 原始义务单边合计、transfer_minor 拟划款合计、avoided_minor 两者之差|
|transfers[]|payer 付款方、payee 收款方、amount_minor 划款额、level 级别，按拟执行顺序排列|

完全抵销时 transfers 为空。减少的划付额不代表利润或手续费节省。
不跨日、不换汇，不验证抵销资格、账户余额或协议授权，不保证全局最少笔数。

## 资源索引

- `engine.py` 提供离线 CLI、示例及报告。
- `test_engine.py` 在同一进程中验证边界、守恒、文档示例及 CLI 入口退出码，不启动子进程。
