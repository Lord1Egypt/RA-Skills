---
name: energy-power-factor-tariff
display_name: "无功电量超额电费核算"
version: "1.0.0"
description: "Group interval readings by billing band and reconcile excess imported reactive energy charges without export offsets."
description_zh: "按时段核算无功免费额度、超额电量和电费，逐项核对账单。"
---
# 无功电量超额电费核算

适用于单表、单账期的分时读数复算和账单差异排查。允许正切值和单价均为**拟议 / PENDING_POLICY_PARAM**，请按适用结算约定复核。仅作辅助核算，不构成最终审计结论。

## 使用示例

在仓库根目录执行，要求 Python 3.10+，仅用标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一，路径为 `-` 时读标准输入。输入为 UTF-8，可含 BOM。
`--format` 可选 json 或 md，默认 md。无效输入或参数向标准错误输出错误信息并返回 1。
有效输入默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，正常或仅 WARNING 返回 0。演示包含三种情况，合计差额 3.00 元。

```json
{
  "bands": [
    {"band":"峰","allowed_tangent":"0.3","tariff":"0.25","billed_charge":"5.00"}
  ],
  "intervals": [
    {"id":"A","band":"峰","start":"2026-01-01T07:00:00","end":"2026-01-01T08:00:00","active_kwh":100,"import_kvarh":20,"export_kvarh":0},
    {"id":"B","band":"峰","start":"2026-01-01T08:00:00","end":"2026-01-01T09:00:00","active_kwh":100,"import_kvarh":60,"export_kvarh":25}
  ]
}
```

示例免费额度 60 kvarh，输入无功 80 kvarh，超额 20 kvarh，应计 5.00 元，差额 0.00 元，仅提示 WARNING。

## 输入结构

根对象仅含非空数组 `bands` 和 `intervals`。各对象按示例字段全量提交，拒绝重复键、额外字段和缺项。

|位置|字段|含义|
|---|---|---|
|bands[]|band|唯一时段标识，至少对应一条读数|
|bands[]|allowed_tangent|允许正切值，直接填比值|
|bands[]|tariff, billed_charge|超额单价（元/kvarh）、该时段账单金额（元）|
|intervals[]|id, band|全局唯一读数标识、已配置的时段标识|
|intervals[]|start, end|同一当地时间基准，YYYY-MM-DDTHH:MM:SS，左闭右开|
|intervals[]|active_kwh|区间有功增量（kWh）|
|intervals[]|import_kvarh, export_kvarh|区间输入和反送无功增量（kvarh）|

- 标识为 1 至 64 个 Unicode 字母或数字、下划线、点、短横线，区分大小写。区间全局按时间递增，允许相邻和间隙，拒绝空区间、倒序、重复和重叠。
- 数值为非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 36 位，可带 1 至 18 位小数。负零按零处理。拒绝布尔值、指数、非有限值、空白和控制字符。

## 规则与边界

每时段分别求和。免费额度为有功合计乘允许正切值，超额为输入无功合计减额度与零的较大值。反送仅列示，时段之间不转移额度。有功为零时额度为零。
全程 Decimal，电量和参数保留精确值。超额乘单价得到应计额，逐时段对应计额和账单额分别按 ROUND_HALF_UP 舍入到分，再相减和汇总。

|条件|结果|
|---|---|
|输入无功小于或等于额度，金额一致|超额为零，无提示|
|输入无功大于额度，金额一致|WARNING / EXCESS，即使单价为零|
|账单减应计大于或小于零|仅报 CRITICAL / CHARGE_MISMATCH，正为多计，负为少计|

不推断时段归属、不补齐缺失区间、不换算累计表底，不判断参数是否适用。合计差额为零仍需检查各时段。

## 输出结构

- JSON 根对象含 `title`（标题）、`policy`（拟议标记）、`disclaimer`（辅助说明）、`bands`、`totals` 和 `alerts`。
- `bands[]` 按配置顺序返回 band、allowed_tangent、tariff、billed_charge、interval_count（整数区间数）、active_kwh、import_kvarh、export_kvarh（三项合计）、allowance_kvarh、excess_kvarh（额度和超额）、expected_charge（应计）、difference（账单减应计）。
- `totals` 含 expected_charge、billed_charge、difference。三个金额字段均为两位小数字符串，其他十进制量为去除多余尾零的普通十进制字符串。
- `alerts[]` 含 level、code（见边界表）及 band，正常为空数组。Markdown 按电量核算、电费对账、核对提示展示。

## 资源索引

- `engine.py` 提供命令行、演示与核算逻辑。
- `test_engine.py` 提供边界、对账和命令行回归测试。
