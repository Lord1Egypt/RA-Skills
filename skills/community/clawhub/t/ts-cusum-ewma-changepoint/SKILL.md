---
name: ts-cusum-ewma-changepoint
display_name: "时间序列变点检测（CUSUM 累积和 / EWMA 指数加权移动平均）与过程均值漂移审计器"
version: "1.0.1"
description: "Detect two-sided process shifts, trace control limits and estimate run lengths."
description_zh: "对按时间排序的遥测、制造过程或业务指标进行双侧均值漂移检测与首个变点分段。"
---
# 时间序列变点检测与过程均值漂移审计器

适用于具有已知稳定基线、近似等间隔的单变量序列。仅供辅助分析，不构成最终审计结论。
所有基线与控制参数（含默认和自定义值）均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录使用 Python 3.10+，无需安装依赖。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input series.json --strict-exit
```

必选且互斥的输入源为 `--demo` 或 `--input <路径>`。可选 `--format json|md` 默认 json。
正常输出返回 0，加 `--strict-exit` 后任一 CRITICAL 返回 2。输入错误写入标准错误并返回 1。
上面三条命令分别返回 2、0、2，第三条使用以下 UTF-8 文件 series.json。

```json
{
  "mu_0": 10,
  "sigma": "2",
  "k": "0.5",
  "h": 5,
  "lambda": 0.2,
  "L": 3,
  "series": [
    {"id":"A","timestamp":"2025-01-01T00:00:00Z","value":10},
    {"id":"B","timestamp":"2025-01-01T00:01:00Z","value":14},
    {"id":"C","timestamp":"2025-01-01T00:02:00Z","value":14},
    {"id":"D","timestamp":"2025-01-01T00:03:00Z","value":14},
    {"id":"E","timestamp":"2025-01-01T00:04:00Z","value":14}
  ]
}
```

示例中 K=1、H=10，C+ 依次为 0、3、6、9、12。D 首次触发 EWMA_UP，E 仍越过
EWMA 上限，同时首次触发 CUSUM_UP。后者回溯到 B，运行长度为 4，变后均值较变前上升 2σ。

## 输入契约

JSON 对象禁止重复键、多余字段和缺失必填字段。数值接受 JSON 数字或同写法字符串，
可有负号，整数部分 1 至 18 位，无多余前导零，可带 1 至 12 位小数。仅 ASCII 数字。
拒绝布尔、指数写法（含 JSON 数字及字符串中的 e/E）、非有限值和数值字符串中的空白。
字段名与字段值均不允许 C0、DEL 或 C1 控制字符，包括 JSON 转义解码后的字符。负零归零。

|字段|必填|边界与默认值|
|---|---|---|
|mu_0|是|基准均值，可负|
|sigma|是|基准标准差，严格大于 0|
|series|是|1 至 100000 个样本对象|
|series[].id|是|唯一字符串，1 至 64 个 Unicode 字母数字、下划线、点或短横线，区分大小写|
|series[].timestamp|是|有效 UTC 日期时间 YYYY-MM-DDTHH:MM:SSZ，严格递增|
|series[].value|是|观测值，可负|
|k|否|≥ 0，默认 0.5|
|h|否|> 0，默认 5|
|lambda|否|0 < λ ≤ 1，默认 0.2|
|L|否|> 0，默认 3|

## 规则与边界

K=kσ，H=hσ，双侧初值均为 0，Z₀=μ₀。i 从 1 开始。

|序列|计算|CRITICAL 条件|
|---|---|---|
|CUSUM_UP|C⁺ᵢ=max(0,C⁺ᵢ₋₁+xᵢ−μ₀−K)|C⁺ᵢ > H|
|CUSUM_DOWN|C⁻ᵢ=max(0,C⁻ᵢ₋₁+μ₀−xᵢ−K)|C⁻ᵢ > H|
|EWMA_UP / EWMA_DOWN|Zᵢ=λxᵢ+(1−λ)Zᵢ₋₁|Zᵢ > 上限或 Zᵢ < 下限|

控制限为 μ₀ ± Lσ√vᵢ，其中 v₀=0，vᵢ=λ²+(1−λ)²vᵢ₋₁，
等价于 λ[1−(1−λ)^(2i)]/(2−λ)，渐近方差因子为 λ/(2−λ)。
EWMA 判定从 y₀=0 递推 yᵢ=λ(xᵢ−μ₀)+(1−λ)yᵢ₋₁，以 yᵢ 的符号区分方向。
仅当 yᵢ² > (Lσ)²vᵢ 时越界。引擎用 Decimal 向下和向上舍入包住偏差与控制限半宽的平方，
结合渐近半宽判断。仍无法确定时，对有限时间公式通分后用整数精确比较。
报告按 Decimal 96 位有效数字和 ROUND_HALF_UP 计算，Z 由 μ₀+yᵢ 得到。
报告中的 yᵢ、vᵢ 递推保留 128 位有效数字。Decimal.sqrt() 在 vᵢ 能用 96 位精确表示时
使用 96 位，否则使用 128 位，半宽再按 96 位计算。
显示值可能因舍入而相等或与精确判定不同，逐点越界以 `flags` 为准。
恰好触线不报警。每个方向连续越界仅首点发出事件，回到界内或线上后再次越界可重报。
监测轨迹报警后不清零。CUSUM 起点取该方向最近一次为零后的首点，含起点计算运行长度。
EWMA 单独越界不推断起点。起点为统计估计，孤立大值也可能越界。

仅按首次 CUSUM 事件的起点分段，起点归变后。无此事件则全段归变前。
每段独立从零重放双侧 CUSUM，每次越界后两侧清零，经验平均运行长度（ARL）仅平均完整运行，
未报警尾段单列。漂移法假定每点等于段均值 m，当 d=|m−μ₀|−K > 0 时，
估算 ARL 为 floor(H/d)+1，否则不可估。该近似忽略随机波动，经验值也可能受短样本和截尾影响。
运行长度按样本计，不插值，不校正自相关、趋势或季节性，不提供尖峰分类、预测或因果证明。

## JSON 输出

计数和运行长度（run_length）为整数，其他计算数值为普通十进制字符串，去除小数末尾零。
绝对值小于 10⁻⁹⁶ 的衰减尾数输出时舍入至 96 位小数。缺段、无法比较或不可估时为 null。
Markdown 逐点表与分段表小数通常保留 12 位，舍入为零时沿用 JSON 精度。

- `policy`、`disclaimer` 为拟议标记与辅助说明。`status` 为 OK 或 CRITICAL。
- `parameters` 包含 mu_0、sigma、k、h、lambda、L、K、H。
- `trace[]` 按序列出 id、timestamp、value、c_plus、c_minus、z、lcl、ucl、flags（当点越界代码数组）。
- `alerts[]` 包含 level（CRITICAL）、code（规则表中的单个代码）、id、timestamp（报警点）、
  onset（起点时间）、run_length（至报警点的样本数）。EWMA 后两项均为 null。
- `regimes.pre`、`regimes.post` 各为 null 或含 start、end（含两端时间）、count、mean、
  completed_runs、censored_count（未完成尾段长度）、empirical_arl、drift_arl 的对象。
- `regimes.shift_sigma` 为（变后均值−变前均值）/σ，`regimes.magnitude_sigma` 为其绝对值，
  `regimes.drift_arl_delta` 为变后减变前的漂移法 ARL。

## 资源索引

- `engine.py` 提供命令行、内置演示、检测与报告。
- `test_engine.py` 包含边界、输入、文档示例和进程内命令行回归测试。
  在仓库根目录单独验证本技能可运行
  `python -X utf8 -m unittest discover -s 248_ts_cusum_ewma_changepoint -p "test_*.py" -v`。
