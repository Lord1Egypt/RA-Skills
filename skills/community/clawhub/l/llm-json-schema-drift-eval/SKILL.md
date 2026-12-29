---
name: llm-json-schema-drift-eval
display_name: "大模型结构化输出（JSON Schema）一次合规率、重试成本税与字段漂移评测器"
version: "1.0.1"
description: "Compare paired structured outputs, retry token costs and field null rates offline."
description_zh: "离线复核模型或提示词换版前后的函数调用参数、首轮合规率、修复费用和空值漂移。"
---
# 结构化输出换版评测

适用于上线回归、SLA 复核及重试预算分析。仅作辅助工具，不构成最终审计结论。
Python 3.10+ 标准库，离线运行。只检查结构，不核实业务事实、检索质量或 pass@k。

## 使用示例

在技能目录执行。必须二选一指定 `--demo` 或 `--input <path.json>`。
`--format json|md` 默认 json。正常返回 0，输入或参数无效返回 1。
启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 仍返回 0。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input sample.json --strict-exit
```

将下列内容保存为 UTF-8 文件 sample.json。候选首轮合规率为 0%，全部尝试合规率为 50%，
重试税为 40%，额外成本为 0.0001 美元，严格模式返回 2。

```json
{
  "schema": {
    "type": "object",
    "properties": {
      "qty": {"type": "integer", "minimum": 1, "maximum": 5},
      "note": {"type": ["string", "null"]}
    },
    "required": ["qty"],
    "additionalProperties": false
  },
  "usd_per_million_tokens": 2.5,
  "sla_floor_pct": 95,
  "null_spike_pp": 5,
  "cases": [{
    "id": "pair_1",
    "baseline": [{"raw": "{\"qty\":2}", "tokens": 50}],
    "candidate": [
      {"raw": "{\"qty\":0,\"note\":null}", "tokens": 60, "timestamp_ms": 10},
      {"raw": "{\"qty\":2}", "tokens": 40, "timestamp_ms": 20, "finish_reason": "stop"}
    ]
  }]
}
```

## 输入契约

未注明可选的字段均必填。输入文件使用 UTF-8，可带 BOM。拒绝重复键、未知配置、非有限数、
布尔冒充数字和数字字符串。外层 JSON 解码后，所有键和字符串（含 raw 文本）均禁止
C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），违反时返回 1。
文件本身可使用标准 JSON 排版空白。

配置与模型输出均接受合法 JSON 科学计数法。按数学值判断整数、范围和小数位，
例如 2e0 等于 2，尾随零不占用小数位。超出 Decimal 指数范围的非零数用有效数字与指数
分开比较，仍可用于模型数值、枚举及数值边界。计费量、时间戳和策略参数仍须满足各自限制。

- `schema` 为两版共用的递归 Schema 子集。每层必填 `type`，可用单个类型或非空无重复类型数组。
  类型限 object、array、string、number、integer、boolean、null。数学整数包括 1.0。
- 可选 `properties` 映射非空可打印字段名到子 Schema，默认空对象。
  `required` 默认空数组，只能列已声明字段且不可重复。`additionalProperties` 默认 true，只接受布尔值。
  这些关键字要求类型含 object。数组可用 `items` 统一检查元素，省略则不约束元素。
- 可选 `enum` 为非空、无重复的 JSON 值数组，至少一个成员满足本层及子层约束。
  成员排列不影响判定。对象忽略键顺序，数组按位置比较，布尔与数字区分，数值按数学值比较。
  数值类型可设数字 `minimum`、`maximum`，下界不得高于上界。拒绝其他关键字。
- `usd_per_million_tokens` 为统一计费单价，0 至 10 亿美元，最多 12 位小数。
  两项可选策略参数见下表，范围均为 0 至 100，最多 6 位小数。
- `cases` 为非空配对数组。每项 `id` 唯一，限 1 至 64 个英文字母、数字、下划线或短横线。
  `baseline` 与 `candidate` 均为非空尝试数组，按请求顺序排列，首次通过后不得再有修复。
- 每次的 `raw` 为原始输出字符串，含空串在内的坏输出按失败计入。
  `tokens` 为本次计费总量，整数 1 至 10^12。可选 `timestamp_ms` 为 0 至 10^18 的整数，
  同一样本同一版本内须全有或全无，有则严格递增。
  可选 `finish_reason` 默认 stop，另可用 length、max_tokens，后两者即使可解析也判失败。

内层模型 JSON 的键同样禁止上述控制字符。字符串正文允许 JSON 转义的换行、回车和制表符，
例如外层文件中写 `"raw": "\"a\\nb\""`。内层其他控制字符按 Syntax-Broken 计。
深层容器在标准解码器递归溢出时改用显式栈，枚举比较与 Schema 校验也使用显式栈。
不按嵌套层数扣分。可处理规模受本机内存限制，仍无法处理的递归或十进制运算错误返回 1，
不计为模型语法失败或 SLA 告警。

## 规则与边界

所有策略均为 **拟议 / PENDING_POLICY_PARAM**。两版分别考核。以未舍入计数比较。

|条件|低于|等于|高于|
|---|---|---|---|
|任一合规率与 sla_floor_pct（默认 95%）比较|CRITICAL Below-SLA|通过|通过|
|候选合规率与基线比较（逐指标）|WARNING Compliance-Regression|无|无|
|空值率正升幅与 null_spike_pp（默认 5 个百分点）比较|无|WARNING Null-Spike|WARNING Null-Spike|
|数值与 minimum 比较|失败|通过|通过|
|数值与 maximum 比较|通过|通过|失败|

首轮合规率以首轮同时通过 JSON、Schema 和结束原因检查的样本数除以样本数。
严格合规率以所有通过次数除以全部尝试次数，包含修复。重试税为非首轮 Token / 全部 Token × 100%。
额外美元为非首轮 Token × 单价 / 1000000。不同费率需分批评测。

空值率按首轮显式 null 的样本数除以全部样本数。只统计已声明路径，缺失、无法解析和根值不计空值。
数组同一路径每样本最多计一次。路径用 / 分隔，* 表示数组元素，~0、~1、~2 分别转义 ~、/、*。
仅报告至少一版出现过 null 的路径。候选未上升时即使阈值为零也不告警。

## 报告输出

Markdown 显示策略、免责声明、两版合规与重试汇总、失败明细、首轮空值漂移和预警。
样本 ID、路径和告警目标会转义 Markdown 特殊字符，JSON 保留原始 ID。JSON 字段如下。

- 顶层 `policy`、`disclaimer` 为声明，`cases` 为样本数，`sla_floor_pct`、`null_spike_pp`、
  `usd_per_million_tokens` 为实际参数。计数为整数，其余数值为十进制定点字符串；
  百分比及百分点按 ROUND_HALF_UP 保留最多 6 位，费用不截断。
- `baseline`、`candidate` 各含首轮通过数和百分比 `first_pass_valid`、`first_pass_valid_pct`，
  尝试数、通过数和严格合规百分比 `attempts`、`compliant`、`strict_schema_compliance_pct`，
  `total_tokens`、`retry_tokens`、`retry_token_tax_pct`、`extra_cost_usd`。
- 每版另含 `failures`（已出现的失败码到尝试次数）与 `details`（失败数组，每项含 `id`、
  从 1 起的 `attempt`、去重排序的 `codes`）。单次可命中多类，不回显原文。
- Syntax-Broken 包括重复键、非有限常量或解析失败。附加标签 Markdown-Fence 表示围栏起始，
  Trailing-Comma 表示解析错误处为逗号后的闭括号，Truncated-JSON 表示疑似末尾截断
  （错误位置在末尾、未闭合字符串、末尾的 `\u` 后仅有 0 至 4 位十六进制数字且缺少右引号，
  或 true、false、null 的非空真前缀）。仅按结束原因认定 Truncated-MaxTokens。
  不剥离围栏或尝试修复，语法诊断受首个解析错误限制。
- Schema 失败码为 Missing-Required、Type-Mismatch、Enum-Hallucination、Extra-Field、Out-Of-Range。
- `null_drift` 数组每项含 `path`、`baseline_pct`、`candidate_pct`、`delta_pp`（候选减基线）。
  `alerts` 数组每项含 `level`、`code`、`target`（版本.指标、指标或字段路径）。

## 资源索引

- [engine.py](engine.py) 提供 CLI、内置脱敏样例和中文 Markdown 报告。
- [test_engine.py](test_engine.py) 在进程内覆盖输入、边界、深层解析、成本、漂移与 CLI 返回码。
