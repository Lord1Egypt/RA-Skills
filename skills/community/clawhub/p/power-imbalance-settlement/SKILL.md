---
name: power-imbalance-settlement
display_name: "电力偏差双价结算与对账"
version: "1.0.0"
description: "Calculate interval imbalance cash flows and reconcile the total against a statement."
description_zh: "按时段核算合同额和双价偏差调整，复核账单总额是否超出容差。"
---
# 电力偏差双价结算与对账

适合已取得完整时段计划、计量和价格数据的账单复核。仅作辅助对账工具，不构成最终审计或结算依据。

## 使用示例

在本目录用 Python 3.10+ 运行。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "expected_count": 2,
  "statement_cash": "5809.50",
  "tolerance": "0.50",
  "intervals": [
    {"interval_id": 1, "contracted_mwh": 10, "metered_mwh": 10.5, "contract_price": 300, "surplus_price": -20, "deficit_price": 360},
    {"interval_id": 2, "contracted_mwh": 10, "metered_mwh": "9.5", "contract_price": 300, "surplus_price": 240, "deficit_price": 360}
  ]
}
```

示例两段分别结算 2990、2820 元，总额 5810.00 元，绝对差额 0.50 元等于容差，返回 OK。
内置演示总额 8810.00 元，账单 9000.00 元，返回 CRITICAL。

- `--demo` 和 `--input <path.json>` 必须二选一。文件使用 UTF-8，可含 BOM。
- `--format json|md` 默认 json，md 输出中文报告。`-h` 或 `--help` 查看帮助。
- 有效输入默认退出 0。加 `--strict-exit` 后 CRITICAL 退出 2，OK 退出 0。
  无效参数、文件或数据退出 1，错误写入标准错误。

## 输入约定

所有字段必填，拒绝重复键和额外字段。数值接受 JSON 数字或普通十进制字符串。
整数部分必填，仅允许 ASCII 数字、可选前置负号和可选的小数点及其后至少一位数字。
数值中禁止空白、控制字符（含 C0、DEL、C1）、科学计数法及非有限值，拒绝布尔值。
JSON 数字和字符串的小数位限制均计入尾零，整数值的小数部分只能全为零。

字符串的整数部分最多 48 位，前导零只计入这 48 位。下表中的数值范围及整数位数按去掉前导零后的值判断。
例如，合同价字符串由 22 个零后接 `300` 组成，整数部分占 25 位，按 3 位数值 300 结算。
未加引号的数字遵循 JSON 语法，整数部分不能有多余前导零。

|根字段|要求|
|---|---|
|expected_count|事先确定的应有时段数，1 至 999999 的整数值，小数最多 12 位（含尾零）|
|intervals|等长非空数组，按时间先后排列|
|statement_cash|账单总额，元，可负，整数部分最多 48 位，小数最多 2 位|
|tolerance|非负绝对容差，元，位数同账单，拟议 / PENDING_POLICY_PARAM|

每个时段包含以下字段。电量、单价去掉前导零后整数部分最多 24 位。编号及电量、单价最多 12 位小数。

|时段字段|要求|
|---|---|
|interval_id|从 1 到 expected_count 的连续整数值，拒绝重复、断号及乱序|
|contracted_mwh、metered_mwh|合同电量、实测电量，MWh，均非负|
|contract_price、surplus_price、deficit_price|合同价、盈余价、短缺价，元/MWh，均可负|

## 规则与边界

偏差量 d = 实测电量 − 合同电量。时段额 = 合同电量 × 合同价 + 偏差调整。
逐段计算后直接累加，合计按 ROUND_HALF_UP 舍入到分，再取与账单总额之差的绝对值。

|条件|偏差调整或核对结果|
|---|---|
|d < 0|d × 短缺价|
|d = 0|0|
|d > 0|d × 盈余价|
|绝对差额 < 容差|OK|
|绝对差额 = 容差|OK|
|绝对差额 > 容差|CRITICAL|

## JSON 输出

- `title` 为技能标题，`policy` 为“拟议 / PENDING_POLICY_PARAM”，`disclaimer` 为辅助工具声明。
- `expected_count` 和每段 `interval_id` 为整数，其余业务数值均为十进制字符串，负零归零。
- `intervals` 保留每段六个输入字段，另含 `delta_mwh` 偏差量、`contract_cash` 合同额、
  `adjustment_cash` 偏差调整和 `interval_cash` 时段额，均去除无意义的小数尾零。
- `total_cash` 结算总额、`statement_cash` 账单总额、`absolute_gap` 绝对差额、
  `tolerance` 容差均保留两位小数。`status` 为 OK 或 CRITICAL。

完整性检查依赖外部提供的应有时段数及编号，无法识别重新编号且同步缩减应有数量的遗漏。
不推断日历、税费、损耗或适用政策。使用前应核实价格、容差与舍入口径。

## 资源索引

- `engine.py` 提供命令行、计算和报告。
- `test_engine.py` 在当前进程内运行标准库单元测试和命令行入口回归测试。
