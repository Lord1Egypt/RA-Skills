---
name: coupon-bogo-basket
display_name: "满减赠品叠加与退货重算"
version: "1.0.0"
description: "Enumerate promotion bundles, allocate cents and audit partial refunds offline."
description_zh: "枚举满减与赠品组合，逐行分摊优惠，回放退货并识别超退与补贴超限。"
---
# 满减赠品叠加与退货重算

适用于离线结账试算、优惠分摊对账和退货复核。全部业务规则及门槛均为**拟议 / PENDING_POLICY_PARAM**。
仅供离线辅助测算，须经专业复核，不构成最终审计结论。

## 使用示例

在技能目录执行，Python 3.10+，仅用标准库。

```console
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input order.json --format json --strict-exit
```

每次测算必须指定一次 `--demo` 或一次 `--input <path.json>`。输入路径不能为空，`--input=order.json` 与 `--input order.json` 等价。
测算时缺少来源、混用两种来源、重复 `--demo` 或重复 `--input`（无论路径是否相同、先后顺序如何）均在读取订单前返回 1，不输出报告。
`-h` 或 `--help` 在参数校验通过后显示帮助并返回 0，可单独使用或带一个来源，不读取订单。帮助参数位于重复或混用来源之前、之间或之后时，均返回 1，错误写入标准错误，标准输出为空。
可选 `--format json|md`，默认 md。
输入或参数无效返回 1，错误写入标准错误。成功输出返回 0，启用 `--strict-exit` 时任一阶段有 CRITICAL 返回 2，仅 WARN 仍返回 0。

下例为 order.json，结账选 C、G，应付 85.00。退回一件 A 后应付 70.00，累计实退 20.00，需追回 5.00，严格模式返回 2。

```json
{
  "lines": [{"id":"A","price":"50.00","qty":2},{"id":"B","price":20,"qty":1}],
  "offers": [
    {"id":"C","kind":"coupon","eligible":["A"],"threshold":100,"amount":15,"group":"X"},
    {"id":"G","kind":"gift","eligible":["A"],"threshold":100,"item":"B","qty":1}
  ],
  "subsidy_limit":35,
  "returns":[{"seq":1,"items":[{"id":"A","qty":1}],"refund":20}]
}
```

## 输入结构

UTF-8 JSON 对象，可带 BOM。拒绝重复键、额外字段和缺失必填字段。仅下述标为可选的字段可省。
输入路径、JSON 键名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义解码后的控制字符。字符串外允许标准 JSON 空白。
标识符为 1–40 个 ASCII 字母、数字、下划线或连字符，区分大小写。商品和优惠各自 ID 唯一。
数字可用普通十进制数或十进制字符串（`-?[0-9]+(?:[.][0-9]+)?`），最长 48 字符。两种形式均拒绝科学计数法，不接受布尔值、数字内的空白或非有限值。负零归零。
金额单位元，非负、最多两位小数、最大 10^15。件数与序号为正整数，允许整值小数，最大 10^12。

- lines 为 1–100 个商品行，每行 id、price（正单价）、qty（含赠品的总件数）。
- offers 为 0–10 个优惠。共用 id、kind、eligible（非空且无重复的商品 ID 数组）、threshold（金额门槛），可选 group（互斥组标识符，省略则无组）。
  - kind 为 coupon 时另需 amount（正面额）。
  - kind 为 gift 时另需 item（赠品商品 ID）、qty（赠送件数，不能超过原单该行件数）。
- subsidy_limit 为各阶段共用的商户补贴上限。
- returns 可选，默认空数组，最多 50 次。每次含 seq（严格递增序号）、refund（本次实际退款）、items（非空数组，每项含 id 和 qty，同次行不重复，累计不超购入量）。

## 规则与边界

|判定|小于|等于|大于|
|---|---|---|---|
|正计价基数与 threshold|不适用|适用|适用|
|合计赠件与剩余件数|可预留|可预留|剔除组合|
|累计实退与原应付减重算应付|WARN REFUND_DUE|无退款提示|CRITICAL EXCESS_REFUND|
|实际补贴与 subsidy_limit|正常|正常|CRITICAL SUBSIDY_OVERRUN|

1. 每项优惠最多一次，同组最多一项。枚举含空集的子集，先扣除所有赠件，再按各 eligible 内剩余原价合计验门槛。基数为零始终不适用。同一行可买赠，赠件不能为自身凑单。
2. 券按 ID 升序逐张抵扣，以适用行当前净额合计封顶，零抵扣组合剔除。按净额权重分配整数分，先取商，再按余数降序补分，余数相等时按商品 ID 升序补分。Decimal 精度 80，金额按 ROUND_HALF_UP 统一到分。
3. 应付最低优先，同价取优惠数最少，再取 ID 序列字典序最小。每次从原结账选中优惠重新枚举子集，按剩余件数重算。若重算应付超过原应付，差额也计入需追回。
4. 假定原单按最优方案足额支付，优惠全由商户承担。实际补贴为剩余原价减原应付加累计实退，最低为零。各阶段独立留痕，超退和超限可能重叠，不能相加。未建模运费、税费、外部出资、补收流水或换券。

## JSON 输出

金额和件数均为十进制字符串，金额固定两位，件数无小数。seq 为 JSON 整数。

- 根对象含 title、policy、disclaimer、subsidy_limit、checkout（结账阶段）、returns（退货阶段数组）、alerts（提示数组）。
- 每阶段含 gross（剩余原价）、quantities（商品 ID 到剩余件数）、options（可用组合数组）、best（选中组合）、subsidy（实际补贴）、overrun（超限额）。
- 组合含 ids（优惠 ID 数组）、discount（总优惠）、payable（应付）。best 另含 allocations（优惠 ID 到商品 ID 到正分摊额，含赠品）、net（商品 ID 到净额）。
- 退货阶段另含 seq、refund、refunded（累计实退）、due（待退）、excess（需追回）。
- alerts 每项含 seq（结账为 0）、level、code，级别及代码见边界表。

## 资源索引

- engine.py 提供离线 CLI 和内置演示。
- test_engine.py 在当前进程内校验 CLI 退出码和文档样例，使用内存中的订单数据，不创建临时订单文件。
