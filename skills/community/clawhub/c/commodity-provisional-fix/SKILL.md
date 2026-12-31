---
name: commodity-provisional-fix
display_name: "大宗商品暂定价尾款清算"
version: "1.0.0"
description: "Reconcile dated price fixes, provisional invoices and prior adjustments for one shipment."
description_zh: "按点价日期逐笔匹配发运量，核算升贴水、未点价暂估及应补退尾款。"
---
# 大宗商品暂定价尾款清算

适用于单批货物、同一数量单位和币种的对账。仅供辅助核算，不构成最终审计结论或付款指令。
未确认的限额均为拟议 / PENDING_POLICY_PARAM。本工具不设额外业务限额。

## 使用示例

进入技能目录，将以下 UTF-8 JSON 保存为 input.json（可带 BOM）。

```json
{
  "shipment_units": "100.00",
  "provisional_price": 4200,
  "premium": "15.5",
  "provisional_invoice": 420000,
  "prior_adjustments": [500, -100],
  "fixes": [
    {"id":"F-A","date":"2026-04-01","quantity":60,"price":4250},
    {"id":"F-B","date":"2026-04-02","quantity":20,"price":4150}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例已点价金额 339240，余量 20 暂估 84000，合计 423240，扣除 420000 和 400 后补付 2840.00，出现 UNPRICED，退出 0。
内置演示含正常、重复及超量记录，严格模式退出 2。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h/--help` 查看帮助。
- 正常或仅 WARNING 退出 0。CRITICAL 默认退出 0，加 `--strict-exit` 退出 2。
- 文件、参数、格式或数值无效均退出 1，错误写入标准错误，无清算报告。

## JSON 输入

字段均必填，拒绝重复键及额外字段。数值可用 JSON 数字或普通十进制字符串，允许前置负号，
整数部分 1 至 36 位，小数部分如有须为 1 至 18 位，均限 ASCII 数字。拒绝空白、布尔值、科学计数和非有限值。
位数为技术格式约束。负零按零处理。

|字段|含义与约束|
|---|---|
|shipment_units|发运量，正数|
|provisional_price|暂定单价，非负|
|premium|单位升贴水，可负，仅计入已点价部分|
|provisional_invoice|实际暂定发票金额，非负，最多两位小数|
|prior_adjustments|历史调整金额数组，正补负退，每笔最多两位小数，可空|
|fixes|点价对象数组，可空，按输入顺序匹配|
|fixes[].id|非空字符串，仅 ASCII 字母、数字、下划线、短横线及 U+4E00 至 U+9FFF，区分大小写|
|fixes[].date|有效公历日期字符串 YYYY-MM-DD，允许同日，倒序无效|
|fixes[].quantity|本次数量，正数|
|fixes[].price|点价单价，非负，且加升贴水后非负|

## 规则与边界

|条件|结果|
|---|---|
|编号与任一前行完全相同|CRITICAL / DUPLICATE_FIX，优先于超量检查|
|本次数量大于匹配前余量|CRITICAL / EXCESS_QUANTITY，不拆分|
|本次数量等于余量|全部匹配，余量归零|
|本次数量小于余量|扣减本次数量，结算时余量仍为正则 WARNING / UNPRICED|
|尾款小于、等于、大于零|分别为退回、结平、补付|

冲突行不占用余量，继续校验后续行。任一冲突使整批拒绝清算。无效输入优先于冲突。
同日同量同价但编号不同视为不同点价。每笔金额 = 数量 ×（点价单价 + 单位升贴水）。
合计 = 逐笔金额之和 + 余量 × 暂定单价。尾款 = 合计 − 暂定发票 − 历史调整合计。
全程 Decimal，中间结果不舍入，尾款按 ROUND_HALF_UP 保留两位。发票按实录入，无自动反推。
不校验外部凭证、跨批重复、税费或汇率。余量未点价时结果仍含暂估。

## JSON 输出

对象中所有数值均为十进制字符串，发票、历史调整合计和尾款固定两位，其余去掉小数末尾零。

- `title`、`policy`、`disclaimer` 分别为标题、拟议参数标记、辅助核算声明字符串。
- `shipment_units`、`provisional_price`、`premium`、`provisional_invoice` 回显规范化输入，`prior_total` 为历史调整代数和。
- `alerts` 为对象数组，每项含字符串 `level`、`code`（见边界表）和中文 `message`，无提示为空数组。
- `matches` 为匹配数组，每项含 `id`、`date`、`quantity`、`price`、含升贴水金额 `amount` 和本笔后余量 `remaining`。
- `settlement` 对象含已点价量 `fixed_units`、余量 `remaining`、已点价金额 `fixed_value`、余量估值 `provisional_value`、合计 `gross`、有符号尾款 `true_up`。
- CRITICAL 时 `matches` 为空数组，`settlement` 为 null。

## 资源索引

- `engine.py` 提供命令行、计算及报告。
- `test_engine.py` 提供边界、文档示例和命令行测试。
