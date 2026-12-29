---
name: nav-swing-pricing
display_name: "基金申赎摆动定价核算"
version: "1.0.0"
description: "Check net flow triggers, price both order sides and reconcile fund transfers."
description_zh: "按期初份额复核净申赎触发条件、双向结算款和转入基金的差额。"
---
# 基金申赎摆动定价核算

用于同一估值时点的申赎汇总复核。每条记录独立，不跨记录结转。
触发比例与摆动因子均为**拟议 / PENDING_POLICY_PARAM**，须另行确认。
仅供辅助核算，不构成最终审计结论或结算指令。未计税费、交易成本及个别账户的舍入差异。

## 使用示例

在仓库根目录运行，以下输入示例保存为 UTF-8 的 `input.json`。

```json
{
  "cases": [
    {
      "id": "A",
      "base_nav": "1.25",
      "opening_units": 100000,
      "subscription_units": 1000,
      "redemption_units": 9000,
      "trigger": "0.05",
      "swing_factor": "0.01"
    }
  ]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例输入净赎回 8000 份，比例 -0.080000000000，下调后净值 1.2375。
申购款 1237.50 元，赎回款 11137.50 元，两种口径均转入 100.00 元，退出码 0。

`--input 路径` 与 `--demo` 必选其一。`--format json|md` 默认 md。
正常或仅提示返回 0。`--strict-exit` 使含 CRITICAL 的报告返回 2，演示含两类冲突。
文件、参数或输入无效时整批返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。

## 输入与边界

根对象仅含非空数组 `cases`。每项恰含以下七个字段，禁止重复键。
`id` 为批内唯一、区分大小写的 1 至 64 位字符串，仅限 ASCII 字母、数字、下划线和连字符。
其余字段用非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 24 位，小数部分若有为 1 至 12 位。
负零归零，拒绝布尔、空白、指数、非有限数和控制字符。比例 0.05 表示 5%。

|字段|范围与含义|
|---|---|
|base_nav|基准净值，元每份，严格大于零|
|opening_units|期初份额，零时触发 ZERO_OPENING|
|subscription_units|申购份额，可超过期初|
|redemption_units|赎回份额，等于期初允许，超过期初触发 EXCESS_REDEMPTION，当期申购不抵扣|
|trigger|触发比例，闭区间 [0, 1]|
|swing_factor|摆动幅度，区间 [0, 1)，为零时即使越线也不改价|

净份额 N 为申购减赎回，比较绝对净份额与期初份额乘触发比例的精确值 T。

|条件|是否触发|实际因子|
|---|---|---|
|绝对值小于 T|否|0|
|绝对值等于 T|否|0|
|N > T|是|正摆动幅度|
|N < -T|是|负摆动幅度|

## JSON 输出

- 根对象含 `policy`（拟议标记）、`disclaimer`（辅助声明）、`cases`（按输入顺序）。
- 每项含 `id`、`inputs`（上表六个数值）、`net_units`（N）、`alerts` 和 `settlement`。
- `alerts` 正常为空数组。每项含 `level`（CRITICAL）、`code`（上表冲突码）和 `message`（中文原因）。
  冲突可并存，该条 `settlement` 为 null，其他记录独立处理。
- 数值均输出十进制字符串。净值、份额、输入及因子保留精确值并去掉小数尾零。
  比例展示和金额按 ROUND_HALF_UP 舍入。正常 `settlement` 含下列字段。

|字段|算法|
|---|---|
|net_ratio|N 除以期初，展示 12 位小数|
|triggered|是否严格越线，JSON 布尔值|
|applied_factor|带方向的实际因子|
|swung_nav|基准净值乘以（1 加实际因子），不提前舍入|
|subscription_amount|申购份额乘结算净值，保留两位|
|redemption_amount|赎回份额乘同一结算净值，保留两位|
|transfer_to_fund|N 乘以（结算净值减基准净值），最后保留两位|
|cash_transfer|结算申购款减赎回款，再减按基准净值计算的净收款，两种净值下均逐侧舍入到分|

两种转入额反映同一价差，不相加。逐侧舍入可能产生尾差，负的现金差额表示净流出。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 与内置演示。
- `test_engine.py` 覆盖定价边界、输入校验、文档示例与命令行退出码。
