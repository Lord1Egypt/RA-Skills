---
name: inventory-retail-method
display_name: "零售存货成本率还原"
version: "1.0.0"
description: "Estimate ending inventory cost using retail before markdowns and flag inconsistent balances."
description_zh: "按降价前零售额计算成本率，估算期末存货成本，提示非正分母与负余额。"
---
# 零售存货成本率还原

适用于零售存货期末估算与分批复核。仅供辅助测算，不构成最终审计结论。
未经确认的政策阈值均为拟议 / PENDING_POLICY_PARAM，本工具未设业务阈值。
各批次独立，需自行保证同批金额的币种、期间和计价口径一致。工具不核实凭证或盘点结果。

## 使用示例

在仓库根目录使用 Python 3.10+。将以下 UTF-8 JSON 保存为 input.json。

```json
{
  "items": [
    {
      "id": "A",
      "opening_cost": 600,
      "opening_retail": 1000,
      "purchased_cost": "900.00",
      "purchased_retail": 1400,
      "net_markups": 100,
      "markdowns": 200,
      "sales": 1500
    }
  ]
}
```

```sh
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件的可供销售成本为 1500，分母为 2500，成本率为 0.600000，余额为 800，期末成本为 480.00，无预警。
内置演示另含超额销售和零分母批次。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
正常输出返回 0，加 `--strict-exit` 后任一 CRITICAL 返回 2。输入或参数无效时向标准错误输出提示并返回 1。
`-h` 或 `--help` 显示帮助。

## 输入

根对象只含非空数组 `items`。每个对象严格包含以下字段，拒绝重复键。

|字段|含义|
|---|---|
|id|批次标识，1 至 64 个 ASCII 字母、数字、下划线或短横线，区分大小写且唯一|
|opening_cost / opening_retail|期初成本 / 期初零售额|
|purchased_cost / purchased_retail|购入成本 / 购入零售额|
|net_markups|净加价，可为负|
|markdowns / sales|降价额 / 销售额，均按正向扣减量输入|

金额接受 JSON 数字或同格式字符串。仅净加价可小于零。负零归零。
整数部分 1 至 30 位，除单个零外无前导零，可附小数点及 1 至 6 位小数。
只用 ASCII 数字，可带前置负号。拒绝空白、布尔值、非有限数和科学计数法。

## 输出与边界

JSON 根对象含字符串 `title`、`policy`、`disclaimer` 和按输入顺序排列的 `items` 数组。
每项含原 `id`、以下五个计算字段和 `alerts` 数组。计算值为十进制字符串，零统一为 "0"。

|字段|计算及精度|
|---|---|
|available_cost|期初成本 + 购入成本，精确值|
|retail_denominator|期初零售额 + 购入零售额 + 净加价，精确值|
|cost_ratio|可供销售成本 ÷ 分母，按小数显示 6 位|
|remaining_retail|分母 − 降价额 − 销售额，精确值|
|ending_cost|余额 × 未舍入成本率，显示 2 位|

仅输出时按 ROUND_HALF_UP 舍入。每条预警含 `level`（CRITICAL）、`code` 和中文 `message`。无预警时数组为空。

|原值条件|结果|
|---|---|
|分母 < 0 或 = 0|NONPOSITIVE_DENOMINATOR，成本率和期末成本为 null|
|分母 > 0|计算成本率，即使超过 1 也不单独告警|
|余额 < 0|NEGATIVE_REMAINDER，期末成本为 null，可与分母预警并存|
|分母 > 0 且余额 = 0 或 > 0|期末成本分别为零或按公式计算|

Markdown 列出分批测算及风险提示，空值显示为破折号。

## 资源索引

- `engine.py` 提供命令行、演示和计算逻辑。
- `test_engine.py` 验证边界、输入约束、文档示例和退出码。
