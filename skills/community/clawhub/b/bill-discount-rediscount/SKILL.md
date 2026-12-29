---
name: bill-discount-rediscount
display_name: "贸易票据贴现与转贴现利差"
version: "1.0.0"
description: "Calculate two discount prices, net spread and simple annualized yield from actual calendar days."
description_zh: "按两笔交易各自的利率和计息基数测算票据买入价、转售价、扣费利差与简单年化收益率。"
---
# 贸易票据贴现与转贴现利差

适用于复核贸易票据报价、比较不同转售日期或费用方案。仅供辅助测算，不构成最终审计结论或交易建议。未核验票据真实性、追索权、信用风险或交易资格，不自动计入税款及资金成本。

## 使用示例

在仓库根目录运行。使用自有输入时，将下方 JSON 保存为 `bills.json`。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input bills.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。输入为 UTF-8，可含 BOM。`--format json|md` 默认 md。`-h` 或 `--help` 查看帮助。
输入或参数无效时整批失败，错误写入标准错误，返回 1。成功默认返回 0。加 `--strict-exit` 后若任一笔为 CRITICAL，仍输出完整报告并返回 2。演示包含三种状态。

```json
{
  "bills": [
    {
      "id": "A",
      "face_value": "1000000",
      "purchase_date": "2026-01-01",
      "resale_date": "2026-01-31",
      "maturity_date": "2026-04-01",
      "purchase_rate": "0.036",
      "resale_rate": "0.036",
      "purchase_basis": 360,
      "resale_basis": 360,
      "fees": 500
    }
  ]
}
```

示例持有 30 天，买入价 991000.00 元，转售价 994000.00 元，净利差 2500.00 元，简单年化收益率 0.03069290，状态 OK。

## 输入约定

顶层仅含非空数组 `bills`。每项均为对象，下列字段全部必填，拒绝额外字段及重复键。

|字段|含义与边界|
|---|---|
|id|字符串，批内唯一，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|face_value|正面额 F，元，须为分的整数倍|
|purchase_date、resale_date、maturity_date|真实日历日期字符串 YYYY-MM-DD，买入日 < 转售日 < 到期日|
|purchase_rate、resale_rate|非负年贴现率，以小数表示，0.036 表示 3.6%|
|purchase_basis、resale_basis|各腿年计息天数，正整数，可写作 360.0|
|fees|两腿费用合计，非负，元，须为分的整数倍|

数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 24 位，若有小数点则其后 1 至 12 位。仅允许 ASCII 数字和可选前置负号、小数点。负零按零处理。拒绝布尔值、非有限值和科学计数法（包括 `1e2` 和 `"1e2"`）。所有字段值均拒绝空白和控制字符（含 C0、DEL、C1）。

## 计算与边界

按实际日历日期相减，不调整节假日。每腿剩余天数 d 为到期日减交易日，持有天数 h 为转售日减买入日。
每腿价格为 F × (1 − 年贴现率 × d / 该腿基数)，任一原价 ≤ 0 则输入无效。
净利差 S = 转售价 − 买入价 − fees。简单年化收益率 = S × 365 / (买入价 × h)。
采用 Decimal 通分计算，以舍入前的金额判断盈亏。仅展示时用 ROUND_HALF_UP 舍入，极小非零值可能显示为零。

|拟议 / PENDING_POLICY_PARAM|status|严格模式单笔退出码|
|---|---|---|
|S < 0|CRITICAL|2|
|S = 0|WARNING|0|
|S > 0|OK|0|

## 输出约定

JSON 顶层含字符串 `title`（标题）、`policy`（拟议 / PENDING_POLICY_PARAM）、`disclaimer`（辅助测算声明）及与输入同序的数组 `results`。每项字段如下，Markdown 以中文表格展示相同结果。

Markdown 的票据列使用行内代码，渲染后保留原始 ID。例如，复制示例票据，将第二笔的 `id` 改为 `_A_`、`fees` 改为 3200，两行分别显示 `A`（OK）和 `_A_`（CRITICAL）。JSON 的 `id` 保持原字符串。

|字段|类型及含义|
|---|---|
|id、status|字符串，原标识与盈亏状态|
|purchase_days、resale_days、holding_days|整数，买入剩余天数、转售剩余天数、持有天数|
|face_value、purchase_price、resale_price、fees、net_spread|两位小数字符串，依次为面额、买入价、转售价、总费用、净利差，单位元|
|simple_yield|八位小数字符串，简单年化收益率，未乘 100|

## 资源索引

- `engine.py` 提供命令行、输入校验、计算及报告。
- `test_engine.py` 在同一进程内覆盖边界、异常输入、示例、两种报告的票据标识及退出码。
