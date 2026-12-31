---
name: reverse-split-cash
display_name: "并股零股现金替代核验"
version: "1.0.0"
description: "Pool lots by owner, allocate basis and reconcile cash in lieu of fractional shares."
description_zh: "按持有人汇总并股批次，分摊成本，核对零股现金和损益。"
---
# 并股零股现金替代核验

适用于单次并股的持仓换算、成本复核及现金对账。仅供辅助核验，不构成最终审计结论或税务意见。
换股比例、单价及核验规则均按拟议 / PENDING_POLICY_PARAM 处理。

## 使用示例

从仓库根目录运行。以下示例输入可保存为 input.json。

```json
{
  "old_shares": 3,
  "new_shares": 1,
  "cash_price": "12.00",
  "lots": [
    {"owner_id": "A", "lot_id": "L1", "shares": 2, "basis": "5.00"},
    {"owner_id": "A", "lot_id": "L2", "shares": 2, "basis": "7.00"}
  ],
  "reported_cash": {"A": "4.00"}
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件中 A 共 4 旧股，得到 1 整股和 1/3 零股，整股成本 9.00，零股成本 3.00，应付现金 4.00，损益 1.00，无预警。
内置演示含正常户、现金冲突及亏损，严格模式退出 2。

- `--demo` 和 `--input <path.json>` 必选其一，文件为 UTF-8，可带 BOM。
- `--format json|md` 默认 md。可用 `-h` 或 `--help` 查看帮助。
- 输入或参数错误向标准错误输出提示并返回 1。有效输入默认返回 0。
  加 `--strict-exit` 后，任一 CRITICAL 返回 2，正常或仅 WARNING 返回 0。

## JSON 输入

根对象仅接受下列字段，禁止重复键。数字可用 JSON 数或十进制字符串，整数部分 1 至 30 位，可附小数点和 1 至 12 位小数。
仅 ASCII 数字，负号仅允许负零，禁止布尔、非有限值、指数及空白。所有金额使用同一币种。

|字段|约束|
|---|---|
|old_shares, new_shares|必填正整数，旧股数大于新股数，允许整数形式的小数|
|cash_price|必填，每一新股的正现金单价|
|lots|必填非空数组，每项恰含以下四个字段|
|lots[].owner_id, lots[].lot_id|持有人及全局唯一批次标识，必填非空字符串，区分大小写，禁止首尾空白、控制与格式字符、代理码点、行及段分隔符|
|lots[].shares|必填，正整数旧股数|
|lots[].basis|必填，非负批次总成本|
|reported_cash|可选对象，已知持有人标识映射到非负实报金额，须为分的整数倍，可仅报部分持有人|

## 计算与边界

每户先汇总旧股 S 和总成本 B。令 U = S × new_shares，D = old_shares，U 除以 D 得整数商 Q、余数 R。
整股为 Q，零股为约分后的 R/D。整股成本 B × (U − R)/U，零股成本 B × R/U。
应付现金为 cash_price × R/D，损益为应付现金减零股成本。金额各自按 ROUND_HALF_UP 舍入至分，
损益用舍入前的值计算，展示金额相加减可能有分位尾差。

|条件|处理（拟议 / PENDING_POLICY_PARAM）|
|---|---|
|U 小于、等于、大于 D|分别为不足一股、恰好一股、至少一股且按余数确定零股|
|实报低于或高于舍入后应付额|CRITICAL / CASH_CONFLICT|
|实报相等或未提供|相等通过，未提供跳过对账|
|未舍入损益小于零|WARNING / CASH_LOSS，可与现金冲突并存|
|损益等于或大于零|无亏损预警|

## JSON 输出

- 根对象字符串字段为 title、policy、disclaimer、old_shares、new_shares、cash_price，另有 owners、alerts 两个数组。
- owners 按 owner_id 升序。每项含 owner_id、shares（旧股合计）、pooled_basis（合并成本）、whole_shares（整股）、fraction（精确分数，无零股为 0/1）、whole_basis（整股成本）、fractional_basis（零股成本）、cash（应付现金）、cash_gain（损益）、reported_cash（实报，缺失为 null）。
- 数值均为字符串，股数和比例项为整数，单价保留有效小数，金额固定两位。alerts 每项含字符串 owner_id、level、code、message，无提示时为空数组。

不核实持有人身份、换股条款或单价来源，不处理税费、跨币种或逐批结算。

## 资源索引

- `engine.py` 计算与命令行报告，Python 3.10+ 标准库。
- `test_engine.py` 边界、异常、示例与命令行测试。
