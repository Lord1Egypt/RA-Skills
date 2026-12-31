---
name: credit-vasicek-tail
display_name: "单因子信贷尾部损失测算"
version: "1.0.1"
description: "Estimate portfolio tail and unexpected loss using a supplied normal CDF grid and Decimal interpolation."
description_zh: "用给定的标准正态分布表测算组合预期损失、尾部损失和非预期损失，按可选拟议限额提示风险。"
---
# 单因子信贷尾部损失测算

适用于信贷组合情景分析和限额复核。仅供辅助测算，不构成最终审计结论或授信建议。
所有限额均为**拟议 / PENDING_POLICY_PARAM**，无默认限额。

## 使用示例

在仓库根目录运行，依赖 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --strict-exit
```

必选且仅选 `--demo` 或 `--input <path>`，路径 `-` 表示标准输入。
`--format json|md` 默认 json，`--strict-exit` 可选，`-h` 或 `--help` 显示帮助。
演示使用脱敏模拟数据和粗略表格，非预期损失 86593.78，超过拟议限额 50000，第一条命令返回 2。

以下为 input.json 示例，金额使用同一单位，表格仅用于演示。

```json
{
  "r": 0.36,
  "c": "0.84134",
  "cdf": [{"z": -1, "F": "0.15866"}, {"z": 0, "F": 0.5}, {"z": 1, "F": "0.84134"}],
  "exposures": [{"id": "A", "E": 1000, "L": 1, "p": "0.5"}],
  "ul_limit": "256.005"
}
```

对应 JSON 结果如下。比较时非预期损失恰等于限额，严格模式返回 0。

```json
{
  "title": "单因子信贷尾部损失测算",
  "policy": "拟议 / PENDING_POLICY_PARAM",
  "disclaimer": "仅供辅助测算，不构成最终审计结论或授信建议。",
  "r": "0.36", "c": "0.84134", "z_c": "1", "ul_limit": "256.005",
  "exposures": [
    {"id": "A", "E": "1000", "L": "1", "p": "0.5", "z_p": "0", "x": "0.75",
     "conditional_rate": "0.756005", "expected_loss": "500", "tail_loss": "756.01"}
  ],
  "expected_loss": "500", "tail_loss": "756.01", "unexpected_loss": "256.01",
  "alerts": [{"level": "WARNING", "code": "UL_AT", "message": "非预期损失等于拟议限额"}]
}
```

## 输入约束

UTF-8 JSON 对象，可带 BOM。拒绝重复键、多余字段和缺失必填项。
数值可以是 JSON 数字或十进制字符串，整数部分必填，整数与小数各至多 36 位 ASCII 数字，
可带前置负号。数值字段拒绝布尔值、空白填充、非有限值以及数字或字符串形式的科学计数法。
字段名和字符串值均拒绝 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），
包括 JSON 转义后解码出的控制字符。负零归零。

|字段|规则|
|---|---|
|r|组合相关系数，0 ≤ r < 1|
|c|组合置信度，以小数表示，须在表内|
|cdf|至少两个节点的数组，每项仅含 z 和 F，二者均严格递增，F 在 [0,1]|
|exposures|非空数组，每项仅含 id、E、L、p|
|id|唯一字符串，区分大小写，1 至 64 个字符，仅 ASCII 字母、数字、下划线、点、连字符、基本汉字 U+4E00 至 U+9FFF|
|E|非负敞口|
|L、p|损失率、违约率，均在 [0,1]，p 须在表内|
|ul_limit|唯一可选字段，非负金额，省略则不比较|

## 算法与输出

1. 在相邻节点间用 `((x1-x)y0 + (x-x0)y1)/(x1-x0)` 插值。以 F 为横轴反查 p、c 得 z_p、z_c，保留分子与正分母。
2. 计算 `x = (z_p + sqrt(r) × z_c) / sqrt(1-r)`。当 sqrt(r) 不能用有限小数精确表示时，使用等价式 `(sqrt(1-r) × z_p + sqrt(r × (1-r)) × z_c) / (1-r)`。以 z 为横轴正查 x 得 conditional_rate。r 为零时直接取 p。两向查表均将节点乘以查询值的正分母后与分子比较，允许端点，禁止外推，不设容差。
3. 逐笔计算 expected_loss = E × L × p，tail_loss = E × L × conditional_rate。尾部损失先乘敞口及损失率，再做除法。组合尾部损失按分母归组、通分后加总，再减去组合预期损失得 unexpected_loss，保留负值。

JSON 字段以示例为准。title、policy、disclaimer 为标题、限额状态及声明。
exposures 按原顺序返回。数值均为普通十进制字符串，未设限额时 ul_limit 为 null。
Decimal 平方根精度为 256 位有效数字，插值和逐笔计算精度为 640 位，组合通分时按公倍数位数扩展精度。
无理平方根仍为有限精度近似。按 ROUND_HALF_UP 输出，损失金额保留至多 2 位小数，
z_p、z_c、x 和 conditional_rate 至多 12 位小数，输入值原精度回显，去掉小数尾零。
组合与限额判断使用展示舍入前的值，明细显示值相加可能有尾差。显示金额相同也可能存在小于一分的实际差额。
alerts 为数组，每项含 level、code 和中文 message。

|非预期损失与拟议限额|提示|严格退出码|
|---|---|---|
|未设或小于|空数组|0|
|等于|WARNING / UL_AT|0|
|大于|CRITICAL / UL_OVER|2|
|输入、参数或表范围无效|标准错误流报告错误|1|

不加严格选项时有效报告均返回 0，输入错误仍返回 1。错误信息以 `[ERROR]` 开头，不输出报告。
Markdown 报告依次列出参数和声明、组合损失、风险提示、逐笔测算，使用与 JSON 相同的数值和告警。
模型采用共同相关系数和给定表格，不验证表是否准确反映标准正态分布。
表格过疏会影响尾部估计，需自行核实表源、参数口径和限额适用性。

## 资源索引

- `engine.py` 提供离线 CLI、计算与报告。
- `test_engine.py` 覆盖数值边界、无效输入、文档示例和进程内 CLI 测试。
