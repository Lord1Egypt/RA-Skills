---
name: aircraft-runway-slots
display_name: "跑道尾流间隔吞吐复核"
version: "1.0.0"
description: "Review an ordered single-runway sequence using directed wake gaps and occupancy."
description_zh: "按有向尾流间隔和前机占用滚推可用时刻，复核小时架次和累计延误。"
---
# 跑道尾流间隔吞吐复核

用于单跑道固定顺序方案复核。所有间隔和占用参数均为**拟议 / PENDING_POLICY_PARAM**，无内置运行标准。
仅作辅助工具，不构成最终审计结论，不得用于实际运行放行或管制指令。
不优化顺序，不考虑未录入的前机、天气或其他限制。

## 使用示例

Python 3.10+，在仓库根目录运行。将下列脱敏输入保存为 `slots.json`。

```json
{
  "hour_start_s": 0,
  "separations": [
    {"leader":"H","follower":"M","separation_s":105},
    {"leader":"M","follower":"M","separation_s":60}
  ],
  "flights": [
    {"id":"F1","wake":"H","request_s":3400,"occupancy_s":75},
    {"id":"F2","wake":"M","request_s":"3450","occupancy_s":95},
    {"id":"F3","wake":"M","request_s":3590,"occupancy_s":50}
  ]
}
```

```text
python -X utf8 scripts/engine.py --input slots.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件的可用时刻依次为 3400、3505、3600 秒，窗口内 2 架次，全序列延误 65 秒。
内置演示追加缺少配对且占用为负的第四架，触发两项严重冲突。

- `--demo` 与 `--input <path.json>` 必选其一。用 `-h` 或 `--help` 查看帮助。
- `--format json|md` 默认 json，md 为中文报告。Markdown 表格中的标识和类别、冲突列表中的标识和消息均使用行内代码，保留下划线等原始字符。例如 `__F2__` 与 `F2` 可区分。JSON 保留原值。
- 正常返回 0。指定 `--strict-exit` 且存在 CRITICAL 时返回 2，否则冲突报告仍返回 0。
- 参数或输入无效时返回 1，错误写入标准错误流。

## JSON 输入

UTF-8（可带 BOM），对象字段全部必填，不接受多余字段或重复键。
秒数使用同一时间原点，接受 JSON 数字或十进制字符串，整数部分 1 至 30 位，可带负号及 1 至 12 位小数。
仅 ASCII 数字，JSON 数字和字符串均不接受指数写法。拒绝布尔值、特殊数值、秒数字符串中的空白或正号。负零按零处理。
标识与类别为 1 至 64 个 Unicode 字母或数字、下划线、点、短横线组成的字符串，区分大小写。
所有字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义后解码得到的控制字符。

|字段|约束|
|---|---|
|hour_start_s|非负窗口起点秒数|
|separations|数组，可空。每项含前机类别 leader、后机类别 follower、非负秒数 separation_s。有向键唯一|
|flights|非空有序数组。每项含唯一标识 id、类别 wake、非负请求时刻 request_s、占用秒数 occupancy_s|

## 规则与边界

|条件|处理|
|---|---|
|请求早于前一请求 / 相等 / 晚于|输入无效 / 保持输入顺序 / 正常|
|首机|可用时刻等于请求时刻，假定无前序限制|
|前机占用小于 / 等于 / 大于有向间隔|取间隔 / 取共同值 / 取前机占用，记为 gap_s|
|请求早于 / 等于 / 晚于前机可用时刻加 gap_s|顺延至约束时刻 / 按请求 / 按请求|
|可用时刻在 [起点, 起点 + 3600) 内|按开始时刻计一次，含左端、不含右端。窗外航班仍参与滚推及延误累计|
|相邻有向配对缺失 / 占用小于零|CRITICAL，分别为 UNKNOWN_PAIR / NEGATIVE_OCCUPANCY。反向不替代，末机占用也检查|
|占用或间隔为零|允许，不补默认值|

## JSON 输出

秒数均为十进制字符串，计算与比较使用原精度，仅输出时按 ROUND_HALF_UP 保留最多两位小数，去尾零。
延误先求和再舍入。临界值以 in_hour 为准。

- title、policy、disclaimer 为标题、参数状态、辅助工具声明字符串。
- hour_start_s、hour_end_s 为窗口两端。movements 为窗口内整数架次，total_delay_s 为全序列可用时刻减请求时刻之和。
- flights 为顺序明细数组，每项含 id、wake、request_s、occupancy_s，以及来自前机的 separation_s、gap_s，最早可用时刻 usable_s、延误 delay_s、是否窗内 in_hour（布尔值）。
- 首机的 separation_s 和 gap_s 为 null。配对缺失时两者为 null，前机占用为负时 gap_s 为 null。
- alerts 为数组，每项含 level（CRITICAL）、code（见上表）、id（当前航班）、message（中文说明）。无冲突时为空数组。
- 从首个冲突所在行起 usable_s、delay_s、in_hour 为 null，继续检查后续冲突。此时 movements、total_delay_s 均为 null。

## 资源索引

- `engine.py` — 命令行引擎和内置演示
- `test_engine.py` — 边界、输入、文档示例与命令行测试。测试在当前进程中使用内存输入，不创建临时目录或文件。可在技能目录运行 `python -X utf8 -B -m unittest test_engine`。
