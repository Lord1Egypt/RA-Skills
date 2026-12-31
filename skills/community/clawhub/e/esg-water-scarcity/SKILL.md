---
name: esg-water-scarcity
display_name: "流域缺水加权耗水足迹核算"
version: "1.0.0"
description: "Validate monthly water balances and rank source basins by scarcity-weighted depletion."
description_zh: "核对月度取水、回流和调出，按源流域缺水因子核算并排名。"
---
# 流域缺水加权耗水足迹核算

适用于月度水量台账复核、流域贡献排序和拟议上限检查。本工具仅辅助核算，不构成最终审计结论。
因子由使用方提供，需另行核实其来源、适用期及单位。工具不验证原始凭证，不推定监管标准。

## 使用示例

Python 3.10+，仅标准库。在技能目录运行，将下方 JSON 保存为 input.json 即可使用文件模式。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一，`--format json|md` 默认 md。
`-h` 或 `--help` 显示帮助。输入无效返回 1，错误写入 stderr。
有效报告默认返回 0。启用 `--strict-exit` 后有 CRITICAL 返回 2，无预警或仅 WARNING 返回 0。
演示数据为模拟值，包含 WARNING 和 CRITICAL。

```json
{
  "factors": {"A": "2.5", "B": 1},
  "limit": 220,
  "records": [
    {"basin":"A","month":"2026-01","withdrawal":100,"transfer":10,
     "returns":[{"basin":"A","month":"2026-01","amount":20}]},
    {"basin":"B","month":"2026-01","withdrawal":20,"transfer":0,"returns":[]}
  ]
}
```

示例中 A 的加权调出为 25，加权剩余为 175，贡献排名第一。总量 220，恰好等于上限，无预警。

## 输入约定

UTF-8 JSON 对象，允许 BOM。除 limit 外均必填，拒绝多余字段和重复键。

- factors 为非空对象，键为源流域代码，值为无量纲缺水因子。每个源流域全期使用同一因子。
- records 为非空数组，按 month 非降序，每个 basin 与 month 组合唯一。
  每行含源流域 basin、取水月 month、取水量 withdrawal、跨流域调出量 transfer 和回流数组 returns。
- returns 可为空，每项含接收流域 basin、实际回流月 month、回流量 amount。
  每行按接收流域和月份合并后填报，组合不得重复。回流不得早于取水。
  回流和调出均归属该笔取水且互不重叠，不得跨行重复申报。仅作为接收方的流域无需因子。
- limit 可选，为全部记录加权总量上限（拟议 / PENDING_POLICY_PARAM），无默认上限。
- 流域代码为 1 至 40 位 ASCII 字符，首位英文字母，其余限字母、数字、下划线和短横线，区分大小写。
  月份为 YYYY-MM，年份 0001 至 9999，月份 01 至 12。
- 水量为 m³，加权量为 m³ 当量。数值接受非负普通十进制 JSON 数字或字符串，
  整数部分 1 至 30 位，小数部分若有则 1 至 12 位。负零归零。拒绝布尔值、指数、非有限数、空白和控制字符。

## 核算与边界

|条件|处理|
|---|---|
|同月且同源流域回流|计入 credited，其余回流计入 excluded，不跨期结转|
|excluded 大于 0|该行 WARNING，代码 EXCLUDED_RETURN|
|全部回流加调出小于或等于取水|接受，等于时剩余耗水等于未抵扣回流|
|全部回流加调出大于取水，或缺源因子|拒绝整批，返回 1|
|加权总量小于或等于 limit，或未设 limit|不触发上限预警|
|加权总量大于 limit|CRITICAL，代码 LIMIT_EXCEEDED|

源地耗减 depletion = withdrawal − credited。剩余耗水 remaining = depletion − transfer，
包含未获抵扣的回流。weighted_transfer 和 weighted_remaining 分别为调出、剩余耗水乘以源流域因子。
weighted_total 为两者之和。仅计算源地影响，不另计接收地收益。

## JSON 输出

- title 为标题，disclaimer 为辅助工具声明，policy 为“拟议 / PENDING_POLICY_PARAM”，limit 为上限字符串或 null。
- alerts 为数组，每项含 level、code、message，按月度行顺序列出，最后检查总量。
- monthly 按输入顺序列出 month、basin、factor 和下述九项指标。
- ranking 按流域全期汇总，含整数 rank（从 1 递增）、basin 和九项指标。按未舍入 weighted_total 降序，同值按代码升序。
- totals 为全部记录的九项指标对象。九项为 withdrawal、credited、excluded、transfer、remaining、
  depletion、weighted_transfer、weighted_remaining、weighted_total。

使用 Decimal 原值汇总、比较和排序。九项指标仅输出时按 ROUND_HALF_UP 保留最多六位小数并去尾零，
均为定点字符串。因子和上限保留原精度，整数不带小数点。显示值逐项相加可能有尾差。

## 资源索引

- `engine.py` 提供命令行、输入校验、核算和报告。
- `test_engine.py` 提供边界、示例和命令行回归测试。
