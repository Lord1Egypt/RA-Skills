---
name: tax-installment-basis
display_name: "分期销售毛利递延结转"
version: "1.0.0"
description: "Allocate gross profit to cumulative principal receipts and reconcile deferred profit separately from interest."
description_zh: "按累计实收本金计算分期毛利，分列利息，核对结清尾差并拦截亏损与超收。"
---
# 分期销售毛利递延结转

适用于单笔销售的回款复核与递延毛利台账。仅供辅助测算，不构成纳税申报依据或最终审计结论。
不判断分期资格、税率、利息归属或收入确认法规，不支持退款和多币种。未确认政策参数均为拟议 / PENDING_POLICY_PARAM。本工具没有可配置政策阈值。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。将以下内容保存为 `sale.json`。

```json
{
  "sale_price": "300.00",
  "adjusted_basis": 190,
  "selling_costs": 10,
  "receipts": [
    {"id":"R1","date":"2025-01-08","principal":100,"interest":3},
    {"id":"R2","date":"2025-02-08","principal":100,"interest":2},
    {"id":"R3","date":"2025-03-08","principal":100,"interest":1}
  ]
}
```

```text
python -X utf8 scripts/engine.py --input sale.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件毛利 100.00，比例 0.33333333，逐笔结转 33.33、33.34、33.33 元，利息合计 6.00 元，结清余额 0.00 元。
内置演示在结清后又收本金 0.01 元，触发超收。

- `--demo` 与 `--input <path.json>` 必选其一。输入为 UTF-8，可带 BOM。
- `--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 正常报告返回 0。CRITICAL 默认返回 0，加 `--strict-exit` 返回 2。参数、文件、JSON 或字段错误向标准错误流输出诊断并返回 1。

## 输入约定

两层对象均须提供全部列明字段，拒绝多余字段和重复键。
金额单位为元，允许 JSON 数字或普通十进制字符串，整数部分 1 至 36 位，可带 1 至 2 位小数。
仅用 ASCII 数字，拒绝负值、布尔值、指数、非有限数、空白或正号，负零归零。

|字段|含义与约束|
|---|---|
|sale_price|不含利息的售价，必须大于零|
|adjusted_basis|调整后基础|
|selling_costs|销售费用|
|receipts|非空收款数组，按输入顺序处理|
|receipts[].id|区分大小写的唯一编号，1 至 64 位英文字母、数字、下划线或短横线|
|receipts[].date|有效公历日期 YYYY-MM-DD，允许同日，禁止倒序|
|receipts[].principal、interest|本笔本金和利息，允许纯利息或纯本金，不能同时为零|

## 规则与边界

毛利 = 售价 − 调整后基础 − 销售费用。毛利比例 = 毛利 ÷ 售价。
累计结转 = 累计本金 × 毛利 ÷ 售价，按 ROUND_HALF_UP 舍入至分。
本期结转为相邻累计结转之差，期初为零。递延余额 = 毛利 − 累计结转。
展示比例不回代，利息不计入本金或毛利。

|比较项|小于|等于|大于|
|---|---|---|---|
|毛利与零|LOSS_SALE|保本，正常结转|正常结转|
|累计本金与售价|未结清|结清，递延余额为零|OVERCOLLECTION|

## JSON 输出

金额为两位小数字符串，比例为八位小数字符串，均按 ROUND_HALF_UP 输出。

- `title`、`policy`、`disclaimer` 为标题、政策标记与免责声明字符串。
- `sale_price`、`adjusted_basis`、`selling_costs` 为输入金额，`gross_profit` 为毛利，`gross_profit_fraction` 为毛利比例，亏损时为 null。
- `alerts` 正常为空数组，冲突时包含对象，`level` 为 CRITICAL，`code` 见边界表，`message` 为中文说明。
- `schedule` 为逐笔数组。每行含 `id`、`date`、`principal`、`interest`、累计本金 `cumulative_principal`、本期毛利 `period_profit`、累计毛利 `cumulative_profit`、递延余额 `deferred_profit`。
- `summary` 含已收本金 `total_principal`、利息合计 `total_interest`、未收本金 `outstanding_principal`、已结转毛利 `recognized_profit`、递延余额 `deferred_profit` 和本金结清布尔值 `paid_off`。
- 全部输入先校验。业务冲突时拒绝结转，`summary` 为 null。亏损时明细为空，超收时仅展示首笔冲突之前的明细供核对。

## 资源索引

- `engine.py` 提供命令行、计算和报告。
- `test_engine.py` 覆盖金额边界、输入校验、文档示例和命令行行为。
