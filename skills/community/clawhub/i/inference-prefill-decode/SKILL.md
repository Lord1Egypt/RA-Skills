---
name: inference-prefill-decode
display_name: "推理首包与逐词时延可行域"
version: "1.0.0"
description: "Select the largest measured batch satisfying first-token and completion deadlines."
description_zh: "按整批预填充和解码吞吐量测算首包、逐词步长与完成时间，筛选最大可行批量。"
---
# 推理首包与逐词时延可行域

适用于核对同长度请求的批处理测量表。仅作辅助测算，不构成最终审计结论或性能承诺。
两个期限均为拟议 / PENDING_POLICY_PARAM，须由使用方核实。演示数据为模拟值。

## 使用示例

在技能目录执行。将下方 JSON 保存为 input.json，或用 `--input -` 从标准输入读取。

```text
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--input` 与 `--demo` 必选其一。可选 `--format json|md` 默认为 json。
`-h` 或 `--help` 显示帮助。输入或参数错误返回 1。报告默认返回 0，
开启 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。

```json
{
  "prompt_tokens": 256,
  "output_tokens": 8,
  "fixed_ms": "10.0",
  "first_deadline_ms": 130,
  "completion_deadline_ms": 270,
  "batches": [
    {"id": "A", "batch_size": 2, "prefill_tps": 5120, "decode_tps": 100},
    {"id": "B", "batch_size": 4, "prefill_tps": 6400, "decode_tps": 160}
  ]
}
```

A 的预填充为 100 ms，逐词步长为 20 ms，首包和完成恰好达标。
B 的首包为 195 ms，完成为 370 ms，触发两条 WARNING。最大可行批量为 2，严格退出码为 0。

## 输入契约

UTF-8 JSON 对象（可带 BOM），示例中两级字段均为必填，拒绝重名键和额外字段。
数值接受 JSON 数字或同语法字符串，非负，整数部分最多 30 位，小数最多 18 位。
允许负零并归零，拒绝布尔值、指数、非有限值、空白包裹、前导加号及多余前导零。
标识和数值字符串均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

|字段|含义|
|---|---|
|prompt_tokens、output_tokens|单请求输入、输出 token 数，须为整数，允许 2.00 等整值|
|fixed_ms|每批只计一次的固定延迟，毫秒|
|first_deadline_ms、completion_deadline_ms|从同一起点计算的首包及完成期限，毫秒，前者不得大于后者|
|batches|非空数组，每项为下述测量对象，顺序不限|
|id|唯一且区分大小写，1 至 64 个 ASCII 字母、数字、汉字 U+4E00 至 U+9FFF 或 `_.-`，首位不允许符号|
|batch_size|实测批量，唯一正整数|
|prefill_tps、decode_tps|该批量下整批预填充、解码吞吐量，单位 token/s|

## 算法与边界

令批量为 B，每请求输入 P、输出 O。预填充耗时为 1000 × B × P / prefill_tps，
逐词步长为 1000 × B / decode_tps。首包等于固定延迟加预填充再加一步，
完成等于首包加 (O − 1) 步。时间单位均为毫秒。通分比较，最后才按 ROUND_HALF_UP 显示。

|条件|处理|
|---|---|
|P = 0，O > 0，速率有效|预填充为零|
|O = 1，速率有效|首包与完成相等|
|两项均小于或等于对应期限|可行，取可行记录中最大的批量|
|首包或完成大于期限|逐项 WARNING，FIRST_LATE 或 COMPLETION_LATE|
|O = 0|全局 CRITICAL，EMPTY_OUTPUT，全部不可计算|
|任一速率为零|该行 CRITICAL，ZERO_PREFILL 或 ZERO_DECODE，该行不可计算|
|无可行记录|追加全局 CRITICAL，NO_FEASIBLE_BATCH|

仅按输入测量点筛选，不插值，不假设批量与吞吐量单调。假定同步解码且每步每请求生成一个 token，
不模拟动态组批、排队波动、缓存命中或提前结束。实测数据的真实性须另行核验。

## JSON 输出

- 顶层 title、policy、disclaimer 为标题、期限标记和辅助声明字符串。
- prompt_tokens、output_tokens 为整数；fixed_ms、first_deadline_ms、completion_deadline_ms 为去尾零十进制字符串。
- largest_batch_size 为最大可行批量整数，无可行记录时为 null。
- batches 按输入顺序返回，每项含 id 字符串、batch_size 和 aggregate_prompt_tokens 整数、feasible 布尔值，
  以及 prefill_ms、step_ms、first_ms、completion_ms 四个三位小数字符串。不可计算时四项均为 null，feasible 为 false。
- alerts 为告警数组，无告警时为空。每项含 level、code、message 字符串和 id（全局为 null，否则为批次标识）。

## Markdown 输出

报告列出期限、请求参数、最大可行批量、批次测算表和风险提示。无可行批量时显示“无”，
不可计算的时间显示“—”。表格和告警中的批次标识均用行内代码显示，保留 `A._x_` 等标识的下划线。
全局告警标为“全局”。JSON 中的批次标识始终保留原值。

## 资源索引

- `engine.py` 提供离线 CLI、计算及报告。
- `test_engine.py` 提供标准库 unittest 测试。
- `SKILL.md` 提供契约和可执行示例。
