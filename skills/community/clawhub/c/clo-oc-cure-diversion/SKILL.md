---
name: clo-oc-cure-diversion
display_name: "分层债务超额抵押测试与补救"
version: "1.0.0"
description: "Test cumulative tranche debt and divert available interest to senior principal first."
description_zh: "按顺位逐层测试超额抵押，测算利息转付、未补足还本额及可分配现金。"
---
# 分层债务超额抵押测试与补救

适用于单期分层债务现金流复核。所有测试倍数均标记为 **拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，不构成最终审计结论或付款指令。

## 使用示例

从仓库根目录运行。必选 `--demo` 或 `--input <path.json>` 之一。
`--format json|md` 默认 md，`--strict-exit` 可选，`-h` 或 `--help` 查看帮助。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

将以下内容保存为 UTF-8 的 `case.json`。

```json
{
  "adjusted_par": "90",
  "available_interest": 30,
  "tranches": [
    {"id": "B", "priority": 2, "balance": 40, "k": "1.2"},
    {"id": "A", "priority": 1, "balance": 60, "k": "1.5"}
  ]
}
```

A 层恰好达标。B 层测试时累计本金 100，转付 25 偿还 A，期末 A 为 35、B 为 40。
总体 WARNING，可分配现金 5，严格模式退出 0。内置演示另含未补足情形，严格模式退出 2。

## 输入约束

字段全部必填，拒绝未知字段和重复键。数值可用 JSON 数字或普通十进制字符串，
整数部分 1 至 18 位，小数可选且最多 8 位。禁止指数、布尔、非有限值和空白。
金额统一单位，负零归零。

|字段|含义与约束|
|---|---|
|adjusted_par|调整后资产面值 A，非负|
|available_interest|可用利息，非负|
|tranches|1 至 1000 个分层对象，每层测试一次|
|tranches[].id|唯一、区分大小写，1 至 64 个 Unicode 字母、数字、下划线、点或短横线|
|tranches[].priority|互异正整数，越小越优先，可跳号|
|tranches[].balance|期初本金，非负|
|tranches[].k|本层超额抵押测试倍数，严格大于零|

## 规则与边界

按顺位升序，以此前还本后的余额累计至本层得到 D，A 保持不变。
若 A < kD，转付 min(剩余利息, D − A/k)，依次偿还最优先未清本金，扣减利息后再测试下一层。

|条件|本层状态|处理|
|---|---|---|
|A > kD|OK|不转付|
|A = kD（含 A = D = 0）|OK|不转付|
|A < kD 且剩余利息 ≥ D − A/k|WARNING|已补救，缺口为零|
|A < kD 且剩余利息 < D − A/k|CRITICAL|用尽利息，列示仍需偿还的本金|

各层缺口覆盖的债务可能重叠，不应相加。以 Decimal 交叉相乘判定边界，
计算精度 160 位有效数字，输出最多 64 位小数，ROUND_HALF_UP 舍入并去除尾零。
各列独立舍入，循环小数末位可能有差异。未模拟费用、其他分配限制或实际支付最小单位。

## JSON 输出

金额和倍数为普通十进制字符串，顺位为 JSON 整数。数组均按优先顺序排列。

|层级|字段|
|---|---|
|根对象|policy 参数标记，disclaimer 辅助声明，status 取各层最高严重度（OK、WARNING、CRITICAL）|
|根对象|adjusted_par、available_interest 为期初输入，total_diverted 为总转付，distributable_cash 为剩余利息|
|tests[]|id、priority、k、status 为分层标识、顺位、倍数与本次状态|
|tests[]|debt_before、debt_after 为转付前后累计本金，diverted 为本次转付，interest_after 为结余利息|
|tests[]|unresolved_deficit 为 max(0, debt_after − A/k)，按未舍入值计算|
|tests[].payments[]|id 为受偿层，amount 为本次偿还额，无偿还时数组为空|
|closing_tranches[]|id、priority、balance 为各层标识、顺位和期末本金|

正常退出 0。启用严格模式时总体 CRITICAL 退出 2。参数、文件或数据无效时向标准错误输出错误信息并退出 1。

## 资源索引

- `engine.py` 提供命令行、演示、计算和报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例和命令行退出码。
