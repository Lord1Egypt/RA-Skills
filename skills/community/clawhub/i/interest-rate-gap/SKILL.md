---
name: interest-rate-gap
display_name: "资产负债重定价缺口测算"
version: "1.0.0"
description: "Bucket first resets and estimate signed net interest income changes under rate shocks."
description_zh: "按首次重定价日分桶，计算资产减负债缺口及利率冲击下的净利息收入变化。"
---
# 资产负债重定价缺口测算

适用于静态资产负债表利率情景分析。仅作辅助测算，须人工复核，不构成最终审计结论。
期限桶上界、测算期及情景参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录执行，使用 Python 3.10+。以下输入可保存为 UTF-8 的 `case.json`。

```json
{
  "horizon_days": 365,
  "bucket_upper_days": [30, 90, 365],
  "positions": [
    {"id":"A","side":"asset","balance":"365000","reset_days":30,"pass_through":0.8,"shock_bp":100},
    {"id":"L","side":"liability","balance":365000,"reset_days":90,"pass_through":"0.5","shock_bp":100}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件合计缺口 0.00 元，净利息收入影响 1305.00 元。演示另含负期限，严格模式返回 2。
`--demo` 与 `--input` 必选其一，路径 `-` 表示从标准输入读取 UTF-8 JSON。
`--format` 可选 json（默认）或 md。正常或仅警告返回 0，输入错误返回 1，
CRITICAL 默认返回 0，加 `--strict-exit` 返回 2。用 `-h` 或 `--help` 查看帮助。

## 输入

两层对象均须完整提供所列字段，禁止额外字段或重复键。数值可为 JSON 数字或十进制字符串，
可带负号，整数部分 1 至 30 位，可选小数部分 1 至 12 位，限 ASCII 数字。
禁止指数、非有限值、布尔值及空白。整天可写成 30.00。

|顶层字段|约束|
|---|---|
|horizon_days|正整数天|
|bucket_upper_days|非空非负整天数组，按升序排列|
|positions|非空头寸对象数组|

|头寸字段|约束|
|---|---|
|id|唯一字符串，区分大小写，1 至 64 个 Unicode 字母、数字或下划线、点、短横线|
|side|asset 资产或 liability 负债|
|balance|非负余额，统一为元|
|reset_days|从测算起点至首次重定价的整数天数|
|pass_through|传导系数，闭区间 [0,1]|
|shock_bp|有符号冲击，单位基点|

## 计算与边界

|情形|处理|
|---|---|
|首次重定价日小于或等于首个上界|归首桶，含第 0 天，负期限除外|
|超过前一上界且不超过本桶上界|归本桶，等于上界仍在本桶|
|超过最后上界|UNCOVERED_RESET，排除此笔|
|负重定价天数|NEGATIVE_TENOR，排除此笔|
|重复上界|AMBIGUOUS_BUCKET，暂停全部测算|
|上界逆序、负上界、重复编号或字段不合法|输入错误|
|重定价日等于或晚于测算期末|若桶覆盖，计入缺口，收入影响为零|

缺口 = 资产余额 − 负债余额。逐笔收入影响 = 方向符号（资产正、负债负）× 余额
× 传导系数 × 冲击基点 ÷ 10000 × max(测算期 − 重定价天数, 0) ÷ 365。
各层按未舍入值独立汇总，金额以 ROUND_HALF_UP 保留两位，分项显示值相加可能有尾差。
假设首次重定价后冲击持续至期末，忽略后续重定价、提前偿还、复利和新增交易。

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、参数状态和复核声明字符串，`horizon_days` 为整数。
- `complete` 为布尔值，存在冲突时为 false。此时仅汇总已纳入头寸。
- `alerts` 为数组，每项含 `level`（当前均为 CRITICAL）、`code`（见边界表）、`message` 字符串。
- `details` 按输入顺序列出纳入项，含 `id`、`side`、`balance`、`reset_days`、
  `upper_days`（桶上界）、`remaining_days`（剩余天数）、`income_impact`（收入影响）。
- `total` 含 `assets`、`liabilities`、`gap`、`income_impact`，无纳入项时为 null。
- `buckets` 按上界排列，每项为合计同名四字段及 `upper_days`，空桶为零，重复上界时数组为空。
- 所有金额为两位小数字符串，所有天数为整数。错误信息写至标准错误流。

## 资源索引

- `engine.py` 提供离线 CLI 和内置脱敏演示。
- `test_engine.py` 提供标准库单元测试和进程验证。
