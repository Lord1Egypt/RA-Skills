---
name: context-topk-truncation
display_name: "大模型上下文截断与证据保留"
version: "1.0.0"
description: "Offline deterministic Top-K passage packing and evidence exposure review."
description_zh: "根据已提供的 token 计数、排序分及窗口预留，复核证据截断、丢弃和中段位置。"
---
# 大模型上下文截断与证据保留

适用于检索组装前的离线预算检查及组装规则复盘。全部策略、阈值与告警分级均为拟议 / PENDING_POLICY_PARAM。
仅作辅助工具，不预测回答质量，不构成最终审计结论，须专业复核。

## 使用示例

Python 3.10+，仅标准库。在技能目录运行，以下 JSON 可保存为本地 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
正常返回 0。启用 `--strict-exit` 后，任一 CRITICAL 返回 2，只有 WARNING 或无告警返回 0。
文件、参数或数据错误返回 1，错误写入标准错误。演示包含必保证据截断及普通证据丢弃。

```json
{
  "window_tokens": 100,
  "instruction_tokens": 10,
  "history_tokens": 10,
  "output_tokens": 20,
  "top_k": 2,
  "tie_break": "id",
  "truncation": "prefix",
  "middle_start": "0.25",
  "middle_end": "0.75",
  "passages": [
    {"id":"B","score":"0.90","tokens":40},
    {"id":"A","score":0.90,"tokens":30,"required":true},
    {"id":"C","score":"0.80","tokens":10}
  ]
}
```

示例按 A、B、C 排序。A 完整保留于 [20,50)，B 保留前 30 个 token 于 [50,80)，C 丢弃。
中段为 [20,60)，A、B 均与之相交。两条 WARNING，严格模式返回 0。

## 输入约定

UTF-8 JSON 对象，可带 BOM。除 required 外示例字段均必填，拒绝多余字段及重复键。
数字接受 JSON 数值或十进制字符串，语法为 `-?[0-9]{1,24}(\.[0-9]{1,12})?`，均须非负。
拒绝指数、非有限数、布尔数值和数字字符串中的空白。负零按零处理。计数允许整数值小数。

|字段|约束及含义|
|---|---|
|window_tokens|正整数，窗口总量|
|instruction_tokens、history_tokens、output_tokens|非负整数，指令、历史、输出预留|
|top_k|正整数，可超过候选数|
|tie_break|input 按原顺序，id 按区分大小写的 Unicode 码点升序|
|truncation|prefix 保留能装入的前缀，skip 跳过超长项继续尝试|
|middle_start、middle_end|输入中段相对边界，0 ≤ 起点 < 终点 ≤ 1|
|passages|非空对象数组|
|passages[].id|唯一非空字符串，无首尾空白、C0、DEL、C1、行或段分隔符及孤立代理码点|
|passages[].tokens、score|正整数长度、非负排序分，分数越大越靠前|
|passages[].required|布尔值，默认 false，标注须完整保留，不改变排序|

## 规则与边界

使用 64 位有效数字的 Decimal，ROUND_HALF_UP，排序与区间比较前不舍入。按分降序再按同分规则排序。
预留为指令、历史、输出之和。证据预算取窗口减预留与零中的较大值。

|条件（按顺序判断）|处理|
|---|---|
|预留 > 窗口|CRITICAL / RESERVE_OVERFLOW，证据预算为零，仍列出所有去向|
|预留 = 窗口或 < 窗口|分别可用零或差额，无预留冲突|
|名次 > top_k|TOP_K，不递补，即使同分也按名次切分|
|名次 ≤ top_k 且长度 ≤ 余量|FULL，恰好装满也完整保留|
|长度 > 余量 > 0 且 prefix|PREFIX，耗尽余量|
|其余未装入项|BUDGET，整项丢弃|

必保项部分或全部丢失触发 CRITICAL / REQUIRED_LOSS。普通项部分保留触发 WARNING / TRUNCATED，
完全丢弃触发 WARNING / DROPPED。位置本身不告警。
位置从零开始，按指令、历史、已保留证据连续排列。输入总长 L 不含预留输出及空闲量。
证据区间 [start,end) 与 [L × middle_start,L × middle_end) 有正长度交集才列入中段，端点接触不计。

## Markdown 输出

默认报告列出窗口预算、证据明细、丢弃 ID、中段相交证据及告警。各处证据 ID 中的字母、数字和普通空格原样保留，
其余字符用十进制字符引用表示。例如 `A` 完整保留、必保项 `_A_` 因预算不足被丢弃时，明细、丢弃列表和
`REQUIRED_LOSS` 告警均将 `_A_` 写作 `&#95;A&#95;`，渲染后仍显示为 `_A_`。输入 ID 中的 `&` 也会转义，
因此字面值 `&#95;A&#95;` 与 `_A_` 可区分。JSON 保留原始 ID。

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记与辅助工具声明字符串。
- rules 回显 top_k、tie_break、truncation、middle_start、middle_end。比例与 score 为规范十进制字符串，计数和位置为整数。
- budget 回显 window_tokens、instruction_tokens、history_tokens、output_tokens，另含 reserved_tokens（预留）、available_tokens（证据预算）、used_tokens（装入）、remaining_tokens（余量）、input_tokens（L，冲突时仍计指令与历史）。
- passages 按排名列出 id、score、tokens、required、rank（从 1 起）、reason（上表结果）、kept_tokens、start、end。完全丢弃时两端为 null。
- dropped_ids 为完全丢弃的 ID 数组。middle_positions 为相交证据的 id、start、end 对象数组，展示完整保留区间。两者均按排名排列。
- alerts 为 level、code、message、id 对象数组，窗口冲突的 id 为 null。无告警时为空数组。

## 资源索引

- `engine.py` 提供 CLI 与脱敏演示。仅依赖提供的计数，不分词或读取原文，分隔符等开销须事先计入。
- `test_engine.py` 提供边界、输入校验、文档示例及命令行回归测试。测试输入在内存中构造，在当前进程内验证退出码。
