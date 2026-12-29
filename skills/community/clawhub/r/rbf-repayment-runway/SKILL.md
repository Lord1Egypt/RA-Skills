---
name: rbf-repayment-runway
display_name: "营收分成融资偿付与资金缺口"
version: "1.0.0"
description: "Model capped monthly revenue sharing, payoff dates and incremental liquidity cures offline."
description_zh: "对比多条销售路径，测算月末偿付、未偿余额、结清日、首次跌破现金底线日期及逐月新增补资。"
---
# 营收分成融资偿付与资金缺口

用于复核增长融资条款表和压力情景。仅作辅助测算，不构成最终审计或融资意见，须由专业人员复核。
所有规则和参数均为 **拟议 / PENDING_POLICY_PARAM**，不代表已生效的约定。

## 使用示例

在仓库根目录用 Python 3.10+ 运行，无第三方依赖。将下例保存为 UTF-8 文件 `case.json`。

```json
{
  "share_pct": "10.00",
  "monthly_min": 50,
  "repayment_cap": 120,
  "cash_floor": 100,
  "opening_cash": 120,
  "paths": [
    {
      "id": "试算_A",
      "months": [
        {"month": "2028-02", "revenue": 200, "expenses": 180},
        {"month": "2028-03", "revenue": 900, "expenses": 600}
      ]
    }
  ]
}
```

```text
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例首月付 50，补资前现金 90，首次跌破底线日为 2028-02-29，补资 10。
次月付尾款 70，于 2028-03-31 结清，期末现金 330。严格模式返回 2。

`--demo` 与 `--input 文件` 必选其一。可选 `--format json|md`，默认 md。
`--strict-exit` 下任一路径 CRITICAL 返回 2，只有 OK 或 WARNING 返回 0。
普通模式有效输入返回 0。输入或参数错误向标准错误输出提示，返回 1。`-h` 或 `--help` 查看帮助。

## JSON 输入

各层字段均必填，不接受额外字段或重复键。数值为 JSON 数字或同形字符串，
整数部分 1 至 30 位，无多余前导零、正号、空格或指数。负零按零处理。
金额均为非负元，最多两位小数。各路径独立使用相同条款。

|根字段|含义|
|---|---|
|share_pct|分成百分数，大于 0 且不超过 100，最多六位小数，10 表示 10%|
|monthly_min|月保底，可为零|
|repayment_cap|全期累计偿付上限，须为正，假设此前未偿付|
|cash_floor|月末现金底线|
|opening_cash|首月期初可用现金，已含融资到账款|
|paths|非空路径数组|

每条路径含 `id` 和非空数组 `months`。ID 区分大小写且唯一，限 1 至 64 个
英文字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字。
每月含 `month`（YYYY-MM，年份 0001 至 9999，逐月连续递增）、
`revenue`（当月营收并全额收现）、`expenses`（不含本融资偿付的现金支出）。

## 规则与边界

Decimal 精度 64，理论分成按营收乘分成百分数除以 100，ROUND_HALF_UP 至分。
按自然月最后一日结算。假设足额付款并按需补资，不推算观测期外日期。

|比较|小于|等于|大于|
|---|---|---|---|
|理论分成与月保底|取保底|取相同额|取分成|
|上述金额与期初未偿|付上述金额|付清|仅付剩余额|
|补资前现金与底线|补足差额并记违约|无需补资|无需补资|

补资前现金为期初现金加营收减支出再减偿付。补资后余额结转下月，补资无需偿还。
结清后偿付为零，仍计算理论分成并检查现金底线。期初与月内不单独检测。
未建模账期、假期顺延、利息、税费、到期加速或补资可得性。

## JSON 输出

- 根对象含 `title`、`policy`、`disclaimer`、`assumptions` 四个说明字符串，
  `terms`（输入五个数值字段）和 `paths`（按输入顺序）。金额为两位小数字符串，百分数为去尾零字符串。
- 路径含 `id`、`status`（曾跌破为 CRITICAL，否则期末未清为 WARNING，已清为 OK）、
  `payoff_date`（结清日）、`first_breach_date`（首次跌破日）、`total_paid`（累计偿付）、
  `outstanding`（期末未偿）、`total_cure`（累计补资）、`months`（月表）。
  日期为 YYYY-MM-DD，期内未发生的事件日期为 null。
- 月表每行含 `settlement_date`（结算日）、`revenue`、`expenses`、`share`（理论分成）、
  `payment`（本月偿付）、`outstanding`（累计上限减累计偿付）、`pre_cure_cash`（补资前现金）、
  `cure`（新增补资）、`closing_cash`（补资后现金）。

## 资源索引

- `engine.py` 离线 CLI 与内置演示
- `test_engine.py` 边界、输入、示例和 CLI 回归测试
