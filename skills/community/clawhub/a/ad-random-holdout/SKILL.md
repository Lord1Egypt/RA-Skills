---
name: ad-random-holdout
display_name: "广告留出组增量收益测算"
version: "1.0.0"
description: "Estimate incremental conversions, contribution, net gain and break-even spend by scaling randomized holdouts within strata."
description_zh: "按分层留出组转化率估算未投放时的转化，保留负增量，汇总广告净收益与保本支出。"
---
# 广告留出组增量收益测算

适用于已随机分组、各层互斥、观察期和转化口径一致的广告复盘。每人最多记一次转化。
仅供辅助测算，不构成最终审计结论。工具不验证随机性、跨组污染或统计显著性，也不预测改变预算后的效果。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。将下方 JSON 保存为 input.json。

```json
{
  "strata": [
    {
      "id": "A",
      "treated_count": 800,
      "treated_conversions": 60,
      "holdout_count": 200,
      "holdout_conversions": 10,
      "contribution_per_conversion": "30",
      "spend": "400"
    },
    {
      "id": "B",
      "treated_count": 600,
      "treated_conversions": 24,
      "holdout_count": 100,
      "holdout_conversions": 5,
      "contribution_per_conversion": "40",
      "spend": "100"
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例与内置演示相同。A 层增量 20，B 层增量 -6，合计增量贡献和保本支出均为 360.00 元，
支出 500.00 元，净收益 -140.00 元。三条命令依次返回 0、0、2。

- `--demo` 和 `--input <路径>` 必须二选一。文件编码为 UTF-8，可带 BOM。
- `--format json|md` 默认为 md。使用 `-h` 或 `--help` 查看帮助。
- 输入或参数无效时向 stderr 报错并返回 1。成功生成报告默认返回 0。
  启用 `--strict-exit` 后，存在 CRITICAL 返回 2，仅 WARNING 或无预警返回 0。

## 输入约束

顶层对象仅含非空数组 `strata`。每层必须且只能包含以下字段。所有对象禁止重复键。

|字段|要求|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 个 Unicode 字母或数字、下划线、点、连字符|
|treated_count / holdout_count|投放组 / 留出组人数，正整数|
|treated_conversions / holdout_conversions|对应组转化人数，整数，含 0 和该组人数两个端点|
|contribution_per_conversion|每次转化贡献，未扣广告费，非负，元|
|spend|本层总广告支出，非负，元|

数值接受普通 JSON 数字或十进制字符串，整数部分 1 至 24 位，可带 1 至 6 位小数，
仅使用 ASCII 数字，允许负零并归零。计数可写成整数值小数。拒绝空白、正号、指数、非有限值和布尔值。

## 计算与边界

每层反事实转化 = 留出转化 × 投放人数 ÷ 留出人数。增量转化 = 投放转化 − 反事实转化。
增量贡献 = 增量转化 × 单次贡献。净收益 = 增量贡献 − 支出。
总净收益按各层未舍入贡献之和减总支出计算。固定实验效果时，理论保本总支出等于总增量贡献。

预警阈值均为 **拟议 / PENDING_POLICY_PARAM**，按未舍入值判断。

|判断量|小于零|等于零|大于零|
|---|---|---|---|
|单层增量转化|WARNING，NEGATIVE_LIFT|无预警|无预警|
|总净收益|CRITICAL，NET_LOSS|恰好保本|盈利|
|理论保本支出|非负支出下无解|零支出保本|有正值解|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议规则和辅助声明字符串。
- `strata` 按输入顺序返回各层七个输入字段，并增加 `counterfactual_conversions`（反事实转化）、
  `incremental_conversions`（增量转化）、`incremental_contribution`（增量贡献）、`net_gain`（净收益）。
- `totals` 含 `incremental_contribution`、`spend`、`net_gain`、`break_even_spend`（理论保本支出，保留负值）
  和布尔值 `break_even_feasible`（理论值非负时为 true）。
- `alerts` 为数组，无预警时为空。每项含 `level`、`code`（见表）及 `id`（分层标识，总体预警为 null）。
- 数值均输出十进制字符串。人数、转化数和单次贡献最多六位小数，去尾零。其他金额固定两位小数。
  使用 Decimal 和 ROUND_HALF_UP，显示值相加可能与汇总存在尾差，显示为零的微小亏损仍触发预警。

## 资源索引

- `engine.py` 提供输入校验、测算、报告和命令行入口。
- `test_engine.py` 包含边界、文档示例及命令行回归测试。
