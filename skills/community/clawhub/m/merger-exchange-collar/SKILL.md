---
name: merger-exchange-collar
display_name: "换股并购价格区间与碎股结算"
version: "1.0.0"
description: "Compute a volume-weighted price, apply a merger collar and settle fractional shares per holder."
description_zh: "按成交量加权收盘价和约定区间测算换股比例、逐户整股与碎股现金。"
---
# 换股并购价格区间与碎股结算

用于换股方案试算、价格区间复核与逐户对账。仅作辅助测算，不构成最终审计结论或结算指令。
区间、目标价、越界分级及舍入规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下列 UTF-8 JSON 保存为 input.json。

```json
{
  "closes": [8, "11.00"],
  "volumes": [100, 200],
  "price_band": {"lower": 9, "upper": 12},
  "target_per_share": "7.5",
  "holders": [{"id": "A", "lots": 100}, {"id": "B", "lots": 103}]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件的加权价和换股计价均为 10，比例为 0.75。A 获 75 股，B 获 77 股及 2.50 元，合计 152 股、2.50 元。
内置演示另用越上限情景，严格模式返回 2。

- 必选其一 `--demo` 或 `--input <path.json>`，用 `--input -` 可从标准输入读取。
- `--format json|md` 默认 md。帮助用 `-h` 或 `--help`。
- 正常返回 0。启用 `--strict-exit` 后 CRITICAL 返回 2，仍输出完整结果。输入或参数错误写入标准错误并返回 1。

## JSON 输入

仅接受列出的必填字段，拒绝重复键。数值可用 JSON 数字或普通十进制字符串，整数部分 1–30 位，可带 1–12 位小数。
JSON 数字与数值字符串均拒绝指数记法。拒绝布尔、非有限数、数值内的空白和正号。负零按零处理，所有业务数值须大于零。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义后解码得到的控制字符。

|字段|约束|
|---|---|
|closes|非空收盘价数组，元/股|
|volumes|等长成交量数组，每项为正整数股，按下标对应收盘价|
|price_band|对象，lower 和 upper 分别为正的下限与上限，允许相等，逆序无效|
|target_per_share|每股目标价，元/股|
|holders|非空对象数组，每项含 id 和 lots|
|id|区分大小写的唯一脱敏字符串，1–64 个基本汉字（U+4E00 至 U+9FFF）、ASCII 字母、数字、短横线或下划线|
|lots|该户持有的原股总数，正整数，按股计|

## 规则与边界

P = Σ(收盘价 × 成交量) / Σ成交量。换股比例 = 每股目标价 / 换股计价。

|条件|换股计价|提示|
|---|---|---|
|P < lower|lower|CRITICAL / BELOW_BAND|
|lower ≤ P ≤ upper|P|无|
|P > upper|upper|CRITICAL / ABOVE_BAND|

逐户用原股数乘比例，向下取整发行，余下碎股乘未裁剪的 P，按 ROUND_HALF_UP 四舍五入到分后求和。
不跨户拼股。输入不含时间戳，调用方需核对行情配对、期间、复权口径和持有人归并。不处理税费或交易授权。

## Markdown 输出

默认报告包含拟议参数标记、辅助工具声明、定价与复核结果、逐户结算表及整股和现金合计。
逐户结算表按输入顺序列出持有人、原股数、发行整股、碎股、现金（元）五列。
持有人编号用行内代码显示，保留 `A`、`_A_`、`__A__` 等编号的区别。JSON 中的 id 保持原值。

## JSON 输出

所有数值为十进制字符串。股数输出整数，现金固定两位。加权价、换股计价、比例和碎股最多展示 18 位小数，
按 ROUND_HALF_UP 去尾零，极接近边界时显示值可能舍入到边界。判定和结算使用未按展示精度舍入的值。

|字段|含义|
|---|---|
|policy、disclaimer|拟议参数标记、辅助工具声明|
|lower、upper、target_per_share|区间上下限与目标价|
|vwap、clipped_price、exchange_ratio|P、换股计价与比例|
|holders|按输入顺序的对象数组，每项含 id、lots、whole_shares（整股）、fraction（碎股）、cash（元）|
|total_whole_shares、total_cash|发行整股总数、逐户现金合计（元）|
|alerts|空数组或单个告警组成的数组，对象含 level（CRITICAL）、code（见边界表）、message（中文提示）|

## 资源索引

- `engine.py` 提供离线 CLI、计算与报告。
- `test_engine.py` 覆盖规则、文档示例和命令行。
- `SKILL.md` 记录参数和结算口径。
