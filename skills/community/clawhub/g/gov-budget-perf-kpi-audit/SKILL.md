---
name: gov-budget-perf-kpi-audit
display_name: "财政项目预算绩效目标（产出/效益/满意度）指标量化完整度与执行偏离度审计器"
version: "1.0.0"
description: "Audit nine public budget KPI dimensions, target expressions, spending and weighted achievement."
description_zh: "核对财政绩效指标覆盖、权重、量化目标和预算执行偏离，计算加权分与等级。"
---
# 财政项目预算绩效目标（产出/效益/满意度）指标量化完整度与执行偏离度审计器

用于预算目标申报复核和执行监测。所有阈值、维度要求、评分与分级均为**拟议 / PENDING_POLICY_PARAM**，仅供辅助复核，不构成最终审计结论。

## 调用

在仓库根目录用 Python 3.10+ 运行，全部计算离线完成。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 和 `--input <路径>`，路径为 `-` 时从标准输入读取。文件或标准输入均使用 UTF-8，可带 BOM。
`--format json|md` 默认 md，`-h/--help` 显示帮助。有效输入默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2（演示含超支与未量化），无风险或仅 WARNING 返回 0。参数、读取、结构或数值错误返回 1，错误写入标准错误。

## 输入示例与字段

可将以下模拟数据保存为 sample.json。输出执行率 75.00%，权重 100.00%，总分 96.00，等级优，无预警。

```json
{
  "adjusted_budget": "100000.00",
  "actual_spend": 75000,
  "kpis": [
    {"id":"A","dimension":"产出-数量","weight":20,"target":">=500","actual":400},
    {"id":"B","dimension":"产出-质量","weight":10,"target":"≥95%","actual":95},
    {"id":"C","dimension":"产出-时效","weight":10,"target":"<=30","actual":28},
    {"id":"D","dimension":"产出-成本","weight":10,"target":"≤200","actual":190},
    {"id":"E","dimension":"效益-经济","weight":10,"target":">=5000","actual":5000},
    {"id":"F","dimension":"效益-社会","weight":10,"target":">300","actual":310},
    {"id":"G","dimension":"效益-生态","weight":10,"target":"<10","actual":8},
    {"id":"H","dimension":"效益-可持续","weight":10,"target":"=12","actual":12},
    {"id":"I","dimension":"满意度","weight":10,"target":">=90%","actual":92}
  ]
}
```

两层对象均仅接受示例中的全部字段，拒绝重复键。字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000–001F、U+007F–009F），包括 JSON 转义后得到的控制字符。JSON 结构中的合法空白不受影响。

数值接受 JSON 数字或普通十进制字符串，最多 32 字符，使用 ASCII 数字，整数部分必填，小数点后至少一位，负零归零。拒绝负数、布尔、非有限值和科学计数法（包括 JSON 数字 `1e2` 和字符串 `"1e2"`）。一般上限为 10 的 15 次方。

|字段|要求|
|---|---|
|adjusted_budget / actual_spend|调整预算须正，实际支出可为零，单位元，最多两位小数|
|kpis|1 至 10000 个对象|
|id|唯一且区分大小写，ASCII 字母开头，后接至多 39 个 ASCII 字母、数字、下划线或短横线|
|dimension|精确取示例中的九种之一，每种至少一项，可重复|
|weight|百分数，(0,100]，最多两位小数|
|target|最多 200 字符的单行可打印字符串（按 Python `str.isprintable()` 校验）。去首尾空格后，量化目标须整行匹配比较符、可选 ASCII 空格、数值及可选的紧贴数值的 ASCII `%`|
|actual|同单位实际值，不带单位。实际值和目标数值最多六位小数。满意度始终以 100 为上限。其他维度仅在比较式或单独数值带 `%` 时对两者应用 100 上限，95 表示 95%|

只支持单一阈值。以下规则区分未量化目标与输入错误。

- 仅接受 `>=`、`<=`、`≥`、`≤`、`>`、`<`、`=` 和 ASCII 十进制数。输出将 `≥`、`≤` 分别转为 `>=`、`<=`，去掉比较符后的空格。严格小于零、严格大于对应上限均不可达，返回 1。
- 空串、普通说明、仅比较符或仅数值按未量化处理。单独的 `95%` 仍校验数值范围和精度。普通说明中的数字不参与解析，即使以 `%` 结尾也不改变实际值上限。例如产出数量目标 `提升至105%`、实际值 105 触发 UNQUANTIFIED，严格模式下仅有该预警时返回 0。
- 原文未匹配时，仅为识别错误做 Unicode NFKC 规范化（含全角转半角），再将 `−`、`〜`、`٪`、`٫`、`٬` 分别按 `-`、`~`、`%`、`.`、`,` 检查。此步骤识别所有 Unicode 十进制数字，不会将原文转为有效阈值。
- 含数字且以比较符、`!`、`≠` 或正负号开头的错误表达式，以及仅由数字、`eE`、比较符、`!≠`、空格、`.,~至到–—+-%[]()` 组成且含数字的错误表达式，均返回 1。例如 `!=500`、`<>500`、`==500`、`＞500`、`＜30`、`＝12`、`>=١٠٠%`、`1e−3`、`10-5`、`10~20`、`10〜20`、`80～90%`、`90%～100%`、`10至20`、`10到20`、`(10,20)`、`（10，20）` 均为输入错误。
- 非有限目标值（NaN、sNaN、Inf、Infinity，忽略大小写，NaN 和 sNaN 可带数字后缀）返回 1。前置比较符、`!`、`≠`、正负号或空格，以及尾随空格或重复百分号不改变判定，如 `−Infinity`、`>= inf %`、`NaN %`、`>=NaN%%`。

请先将带单位说明整理为比较式。工具不接收时间戳、区间字段或外部申报执行率，不核实凭证及数据真实性。

## 拟议 / PENDING_POLICY_PARAM 判定边界

|条件|处理|
|---|---|
|实际支出 / 调整预算 < 75%|WARNING SLOW_EXECUTION|
|75% 至 100% 含两端|执行率无预警，按原值判定|
|超过 100%|CRITICAL OVER_BUDGET|
|漏维度|CRITICAL MISSING_DIMENSION，仍按已报权重试算|
|权重合计小于或大于 100.00%|CRITICAL WEIGHT_CONFLICT，保留明细，总分与等级均为 null|
|未量化|WARNING UNQUANTIFIED，保留权重，计零分|
|>= 或 ≥|达到或超过目标得满分，否则按实际值除以目标值|
|<= 或 ≤|低于或等于目标得满分，否则按目标值除以实际值|
|>、<、=|严格按比较结果给满分或零分|
|总分 [90,100]、[80,90)、[60,80)、[0,60)|依次为优、良、中、差|

使用 Decimal 和 ROUND_HALF_UP。未达标时，`>=` 的加权分按「权重 × 实际值 ÷ 目标值」计算，`<=` 按「权重 × 目标值 ÷ 实际值」计算。先乘后除，每项加权分保留六位后求和，总分保留两位再定级。达成率独立计算并显示两位百分数，不参与加权。预算执行预警独立于计分，显示百分比可能因舍入恰落在边界。

例如将上例 A 的权重改为 `10.80`、目标改为 `>=21.6`、实际值改为 `1.589999`，B 的权重改为 `19.20`。A 的加权分由 0.7949995 舍入为 0.795000，合计 89.995000，总分 90.00，等级优。将 A 的目标和实际值分别改为 `<=1.589999` 和 `21.6`，结果相同。

## JSON 输出

- title、policy、disclaimer 分别为标题、拟议标识、辅助工具声明。
- adjusted_budget、actual_spend、execution_pct、weight_sum 为两位小数字符串，后两项以百分数表示。missing_dimensions 为按示例顺序排列的缺失维度数组。
- kpis 按输入顺序返回 id、dimension、weight（两位）、target（标准化比较式，未量化为 null）、actual（定点字符串）、achievement_pct（两位百分数）、points（六位加权分）。数值均为字符串。
- score 为 0 至 100 的两位小数字符串，grade 为中文等级，权重冲突时两者均为 null。
- alerts 为对象数组，每项含 level（WARNING 或 CRITICAL）、code（上表代码）、message（中文说明），无预警时为空数组。Markdown 展示执行与总评、风险提示和指标明细。
