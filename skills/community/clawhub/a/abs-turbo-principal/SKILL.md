---
name: abs-turbo-principal
display_name: "资产证券化加速还本排程"
version: "1.0.0"
description: "Allocate interest and principal by seniority, carry arrears and reconcile turbo repayments."
description_zh: "按档位逐期分配回款，结转欠费欠息，核对超额利差加速还本与剩余现金。"
---
# 资产证券化加速还本排程

适用于分档证券回款试算、欠付复核和顺序还本排程。
费率、票息因子、分配顺序、加速比例及欠付判定均为 **拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，不构成最终审计结论或划款指令。

## 使用示例

在仓库根目录执行，使用 Python 3.10+ 标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input 521_abs_turbo_principal/sample.json --format json --strict-exit
```

第三条命令使用下列 UTF-8 文件 `521_abs_turbo_principal/sample.json`（可带 BOM）。

```json
{
  "turbo_fraction": "0.5",
  "notes": [
    {"id": "A", "balance": 1000, "coupon_factor": "0.01"},
    {"id": "B", "balance": 500, "coupon_factor": "0.02"}
  ],
  "periods": [
    {"period": 1, "interest": 32, "principal": 998, "servicing_fee": 2}
  ]
}
```

示例实付票息 20.00 元，利差 10.00 元，加速还本 5.00 元。
A、B 分别还本 1000.00 和 3.00 元，期末合计 497.00 元，剩余现金 5.00 元，退出 0。

- `--demo` 与 `--input <path.json>` 必选其一。演示第 2 期欠息，第 3 期补清。
- `--format json|md` 默认 md。帮助用 `-h` 或 `--help`。
- 正常输出退出 0。启用 `--strict-exit` 后任一期出现 CRITICAL 退出 2，即使后来补清。参数、文件、数据或核对错误写入标准错误，退出 1。

## JSON 输入

上例给出全部字段，均必填，拒绝多余字段和重复键。数组均非空。
数值可为 JSON 数字或普通十进制字符串，整数部分最多 40 位，不接受布尔、指数、空白或非有限值。
金额单位为元，非负，最多两位小数。比例在 [0,1]，最多 18 位小数。负零归零。

|路径|含义|
|---|---|
|turbo_fraction|各期共用的加速比例|
|notes[]|按优先到次级排列，顺序同时决定付息和还本优先级|
|id|区分大小写的唯一字符串，1 至 64 个英文字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|balance / coupon_factor|初始本金金额 / 每期固定票息因子，直接乘期初本金|
|periods[]|按期号严格递增，跳号不补期|
|period|正整数期号，可带至多两位零小数|
|interest / principal / servicing_fee|利息回款 / 本金回款 / 当期新增服务费金额|

## 分配与边界

按 Decimal 计算，逐档新增票息和每期目标加速额各自用 ROUND_HALF_UP 舍入至分。
初始欠付为零。利息回款先付含上期欠费的服务费，再按档支付期初本金乘因子所得票息及该档上期欠息。
未付部分逐期结转，不计复利，本金清零后仍可补息。本金回款专用于还本。

|条件|结果|
|---|---|
|可用利息小于 / 等于 / 大于该项应付|付尽并记录 CRITICAL / 付清无余 / 余额用于下一项|
|付息后利差为零 / 正数|不加速 / 利差乘加速比例得目标额|
|比例为 0 / 1 / 超出范围|不加速 / 全部利差参与 / 拒绝输入|
|本金回款小于 / 等于 / 大于期初总本金|加速不超过剩余本金 / 无需加速 / 超出部分计入剩余现金|

本金回款与实际加速额合并，依次付清前档才支付后档。剩余现金为未使用利差加未使用本金，当期列出，不滚入下期。
不模拟储备账户、浮息重定价、税费、损失核销或到期违约，期末尚有本金本身不触发告警。

## JSON 输出

金额为两位小数字符串，比例为去尾零的十进制字符串，期号为整数。

- 根对象含 title（标题）、policy（拟议标记）、disclaimer（辅助声明）、turbo_fraction、periods 和 alerts。
- periods[] 含输入的 period、interest、principal、servicing_fee 和下表字段。

|字段|含义|
|---|---|
|fee_due / fee_paid / fee_unpaid|含结转应付服务费 / 已付 / 结转下期|
|coupon_paid / excess_spread|实付票息合计 / 付费付息后剩余利息|
|turbo_target / turbo_paid|目标加速额 / 实际加速额|
|principal_paid / residual_cash|含加速的还本总额 / 剩余现金|
|opening_balance / closing_balance|期初 / 期末总本金|
|cash_gap|两类回款合计减实付费用、实付票息、还本总额和剩余现金，应为零|
|balance_gap|期初总本金减还本总额和期末总本金，应为零|
|notes[]|各档明细，顺序同输入|

每档含 id、coupon_factor、opening（期初本金）、accrued（新增票息）、coupon_due（含欠息应付）、
coupon_paid（实付息）、coupon_unpaid（结转欠息）、principal_paid（还本）、closing（期末本金）。

alerts[] 无欠付时为空。每项含 level（CRITICAL）、period、amount（期末欠付金额）、
code 和 note_id。FEE_SHORTFALL 对应 null，COUPON_SHORTFALL 对应欠息档位 ID。

## 资源索引

- `engine.py` 提供输入校验、计算和报告。
- `test_engine.py` 提供边界、对账和命令行回归测试。
