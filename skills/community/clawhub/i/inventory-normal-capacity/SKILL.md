---
name: inventory-normal-capacity
display_name: "固定制造费用正常产能分摊"
version: "1.0.0"
description: "Allocate fixed overhead to sold units and inventory and reconcile unabsorbed expense."
description_zh: "按正常产能与实际产量的较大值分摊固定制造费用，核对当期费用和舍入尾差。"
---
# 固定制造费用正常产能分摊

适用于期末成本分配和填报复核。每条记录独立计算，同条记录使用统一计量单位，
销量仅含当期产出。未覆盖期初存货、在产品折算及多产品间的费用分配。
正常产能参数为拟议 / PENDING_POLICY_PARAM，需自行确认。
仅作辅助测算，不构成最终审计结论或记账依据。

## 使用示例

在技能目录运行。必选 `--demo` 或 `--input <path.json>` 之一，
`--format json|md` 默认 md，`--strict-exit` 可选，`-h` 或 `--help` 查看帮助。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

将以下内容保存为 UTF-8 的 `input.json`。示例分摊基数 8000，单位费率 6.000000，
已售成本 24000.00，未售存货 12000.00，当期费用 12000.00，尾差 0.00，
核对合计 48000.00。仅有 WARNING，退出 0。

```json
{
  "records": [
    {
      "id": "B",
      "fixed_overhead": "48000.00",
      "normal_capacity": 8000,
      "actual_output": 6000,
      "sold_units": 4000,
      "reported_unabsorbed": "12000.00"
    }
  ]
}
```

## 输入约束

顶层对象仅含非空数组 `records`。禁止重复键和额外字段。

|记录字段|类型与边界|
|---|---|
|id|必填，区分大小写的唯一字符串，1 至 64 个 Unicode 字母数字、下划线、点或短横线|
|fixed_overhead|必填，固定制造费用（元）≥ 0|
|normal_capacity|必填，正常产能 > 0|
|actual_output|必填，实际产量 ≥ 0|
|sold_units|必填，0 ≤ 当期产出中的销量 ≤ 实际产量|
|reported_unabsorbed|可选，填报的未分摊费用（元）≥ 0|

数值可用 JSON 数字或十进制字符串，整数部分 1 至 30 位，若有小数则为 1 至 12 位，
仅用 ASCII 数字和小数点，允许负零并归零。禁止空白、正号、指数、非有限值、布尔值和空值。

## 规则与边界

分摊基数取正常产能和实际产量的较大值。单位费率为固定制造费用除以基数。
已售成本、未售存货和当期费用分别按销量、产量减销量、基数减产量乘以费率计算。
各项先乘后除，使用原始输入，最终按 ROUND_HALF_UP 舍入。

|条件|结果|
|---|---|
|实际产量 < 正常产能且费用为正|WARNING / UNDER_CAPACITY，零产量时全部费用化|
|实际产量 = 正常产能|按正常产能分摊，无未分摊费用|
|实际产量 > 正常产能|按实际产量分摊，无未分摊费用|
|固定制造费用为零|三项为零，不触发低产提醒|
|填报与测算的当期费用按分比较不等|CRITICAL / EXPENSE_CONFLICT，可与低产提醒并存|

正常运行退出 0。严格模式有 CRITICAL 时退出 2（内置演示包含此冲突）。
输入或参数错误写入标准错误并退出 1。

## JSON 输出

顶层对象包含字符串 `title`（标题）、`policy`（参数标记）、`disclaimer`（辅助声明），
以及按输入顺序排列的 `records` 和提示数组 `alerts`。每条提示含字符串
`id`、`level`、`code`、`message`，无提示时数组为空。

记录保留全部输入字段，缺省的 `reported_unabsorbed` 输出 null。其余值均为字符串，
数量去除小数末尾零，金额固定两位小数。新增字段如下。

|字段|含义|
|---|---|
|unsold_units / allocation_base|未售数量 / 分摊基数|
|unit_rate|单位费率，展示六位小数|
|sold_cost / inventory_cost|已售成本 / 未售存货中的固定制造费用|
|unabsorbed_expense|未分摊当期费用|
|rounding_adjustment|展示的固定制造费用减上述三项展示金额之和，可正可负，仅用于核对|
|reconciled_total|三项展示金额加尾差，等于展示的固定制造费用|

## 资源索引

- `engine.py` 提供命令行、计算及报告。
- `test_engine.py` 验证边界、异常、文档示例和退出码。
