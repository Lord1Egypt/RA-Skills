---
name: warrant-cashless
display_name: "认股权证无现金行权核算"
version: "1.0.0"
description: "Calculate net shares, cash in lieu and per-exercise cap and value checks."
description_zh: "逐笔测算净股数、整股和零股折现，核对发行上限及行权价值。"
---
# 认股权证无现金行权核算

适用于行权试算、发行前复核及结算对账。仅供辅助核算，不构成最终审计结论或行权授权。
上限均为拟议 / PENDING_POLICY_PARAM。每笔独立核算，不合并额度，不自动削减发行量。
不核实条款、价格来源、税费或实际交割。仅使用脱敏编号。

## 使用示例

Python 3.10+，仅需标准库。在仓库根目录执行，将下方 JSON 保存为 input.json。

```json
{
  "exercises": [
    {"id": "A", "units": "103", "ratio": 1.5, "strike": 8, "reference_price": 12, "share_cap": 51, "declared_value": "618.00"}
  ]
}
```

```sh
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例净股数 51.5，发行 51 股，零股折现 6.00 元，整股市值 612.00 元，合计 618.00 元，无预警。
内置演示含正常、无内在价值和超限三笔记录。

必须选择 `--demo` 或 `--input <path.json>` 之一。`--format json|md` 默认 md。
有效输入默认退出 0。启用 `--strict-exit` 后有 CRITICAL 退出 2，其余退出 0。
参数或输入错误写入标准错误并退出 1。`-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8 文件可带 BOM。根对象仅含非空数组 `exercises`。每项为下表对象，拒绝多余字段和重复键。
数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，小数点后如有须为 1 至 12 位。
拒绝空白、正号、指数、非有限数、布尔值及负数，负零按零处理。

|字段|要求|
|---|---|
|id|必填，1 至 64 位 ASCII 字母、数字、下划线或短横线，区分大小写且唯一|
|units|必填，行权份数，大于零|
|ratio|必填，每份可换股数，大于零|
|strike|必填，行权价 K，元/股，非负|
|reference_price|必填，参考价 P，元/股，大于零|
|share_cap|必填，该笔非负整股上限，拟议 / PENDING_POLICY_PARAM|
|declared_value|可选，申报行权总额，非负，须为整分，单位元|

## 规则与边界

行权价值 V = units × ratio × max(P − K, 0)。净股数为 V / P。
取 V 除以 P 的整数商作为发行股数，余数即零股按 P 折现的金额。全部比较使用未舍入股数的整数商。

|条件|结果|
|---|---|
|P < K 或 P = K|净股数为零，WARNING / NO_INTRINSIC_VALUE|
|P > K|按正价差计算，无价格预警|
|整股小于或等于上限|无超限预警|
|整股大于上限|CRITICAL / CAP_EXCEEDED|
|整股市值加零股折现与 V 精确不等，或申报金额高于或低于舍入到分的 V|CRITICAL / VALUE_CONFLICT|
|申报额相等或未提供|分别为通过申报核对或仅做内部核对|

## JSON 输出

根对象含 `title`（标题）、`policy`（上限标识）、`disclaimer`（辅助工具声明）、
`results`（按输入顺序的结果数组）、`alerts`（预警数组，无预警为 []）。
每条预警含字符串 `id`、`level`、`code`、`message`，同笔可有多条。

结果逐笔返回全部输入字段，未传的 `declared_value` 为 null。数值均输出为普通十进制字符串，
输入价格保留原精度并去除末尾无效零。金额含申报额固定两位，净股与零股最多八位，采用 ROUND_HALF_UP。
展示值可能进位至整数，不用于反推发行股数。

|新增字段|含义|
|---|---|
|net_shares、issued_shares、fractional_shares|净股数、拟发行整股、零股|
|fractional_cash、stock_value|零股折现、整股市值|
|exercise_value、settlement_value|行权价值、整股市值与零股折现先相加再舍入的合计|
|rounding_delta|展示行权价值减展示整股市值及展示零股折现，舍入尾差不单独触发预警|

## 资源索引

- `engine.py` 提供命令行、核算和中文 Markdown 报告。
- `test_engine.py` 提供边界、异常、文档示例与命令行回归测试。
