---
name: spc-centering-capability
display_name: "制程能力与中心偏移损失测算"
version: "1.0.0"
description: "Estimate pooled within-group variation, Cp, signed Cpk and centering loss."
description_zh: "根据双侧规格和子组测量值估计组内标准差，识别限制侧与偏移损失。"
---
# 制程能力与中心偏移损失测算

适用于同一特性、同一单位、合理分组的连续测量数据。仅作辅助测算，不构成最终审计或放行结论。
所有规格限和告警规则均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。将下例另存为 UTF-8 文件 `sample.json`（可带 BOM）。

```json
{
  "L": -3,
  "U": "3.00",
  "groups": [
    {"id": "A", "measurements": [-1, 0, 1]},
    {"id": "B", "measurements": ["1", "2", "3"]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件得到总均值 1、组内平方和 4、s 为 1、Cp 为 1、Cpk 为 0.666666666667、
偏移损失 0.333333333333，限制侧 UPPER，无告警。内置演示总均值 10.32 超过上限 10.3。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 查看帮助。
- 成功默认返回 0。加 `--strict-exit` 时 CRITICAL 返回 2，WARNING 或无告警返回 0。
- 参数、文件或输入无效时向标准错误输出错误信息并返回 1。

## 输入约定

对象字段全部必填，不接受重复键或额外字段。

|字段|约束|
|---|---|
|L、U|下限、上限，L < U|
|groups|非空子组对象数组|
|groups[].id|区分大小写的唯一非空字符串，禁止首尾空白、C0、DEL、C1、行分隔符、段分隔符及孤立代理码位|
|groups[].measurements|至少两个数的数组，可含负值、零和重复值|

数值接受 JSON 数字或相同写法的字符串。使用 ASCII 十进制，可带负号，整数 1 至 64 位，
除单个 0 外无前导零，小数点后如有小数须为 1 至 32 位。拒绝布尔值、数值字符串中的空白和非有限值。
JSON 数字和数值字符串均禁止科学计数法（含 e 或 E）。

## 规则与边界

N 为全部测量值个数，G 为组数，m 为全部测量值之和除以 N。
每个测量值减去本组均值后平方，合计为 SSE。组内标准差 s = √(SSE / (N − G))。
允许个别组恒定，全部组内均无波动时拒绝，即使各组均值不同。

- Cp = (U − L) / (6s)，Cpk = min(U − m, m − L) / (3s)，保留负号。
- 中心偏移损失 = Cp − Cpk = |2m − U − L| / (6s)，无量纲。
- m 低于规格中点取 LOWER，高于中点取 UPPER，等于中点取 BOTH。越界时仍按此规则。
- 判断用未舍入的总和与 N 倍限值比较，单点越界不单独告警。

|总均值位置|Cpk|告警|
|---|---|---|
|m < L 或 m > U|负|CRITICAL|
|m = L 或 m = U|零|WARNING|
|L < m < U|正|无|

## 输出约定

JSON 为单个对象。Markdown 显示对应中文结果与风险提示。

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，技能标题、拟议标记、辅助工具声明|
|L、U|十进制字符串，原规格限|
|group_count、total_count、df|整数，G、N、N − G|
|mean、within_sse、s|十进制字符串，总均值、组内平方和、组内标准差|
|cp、cpk、cp_minus_cpk|十进制字符串，Cp、Cpk、中心偏移损失|
|limiting_side|字符串 LOWER、UPPER 或 BOTH|
|alerts|空数组或一个含 level（CRITICAL 或 WARNING）、message（中文说明）两个字符串的对象组成的数组|

十进制求和与乘法使用 256 位精度的 Decimal。均值、SSE、组内方差和能力指数的平方以精确分数计算。
对 s、Cp、Cpk 和偏移损失，按比例放大平方值后用整数平方根确定首个舍弃位，Cpk 保留规格距离的符号。
各结果分别按 ROUND_HALF_UP 舍入一次，恰好一半时向远离零的方向舍入。默认保留小数点后 12 位，
微小值增加小数位以保留至少 12 位有效数字。规格限按原值输出。所有十进制字符串省略小数末尾的零，负零写作 0。

例如 L = 0、U = 6.000000000003，单组含 48 个 0 和 1 个 1，SSE = 48/49，组内自由度为 48，
s = 1/7。Cp 的精确值为 7.0000000000035，输出 7.000000000004，无告警，严格模式返回 0。

显示值相减可能与直接计算的损失有尾差。工具不检验稳定性、分布或测量系统，也不设能力合格线。

## 资源索引

- `engine.py` 提供计算、演示与命令行报告。
- `test_engine.py` 覆盖数值边界、非法输入及命令行行为。
