---
name: stream-watermark-late
display_name: "流式水位线迟到丢弃复盘"
version: "1.0.0"
description: "Replay partition watermarks and identify closed-window drops in arrival order."
description_zh: "按到达顺序追踪活跃分区最大事件时间，复盘滚动窗口迟到丢弃及分区配置冲突。"
---
# 流式水位线迟到丢弃复盘

适用于乱序事件复盘、窗口关停边界核对和迟到损失估算。
滞后量、窗宽和告警规则均为拟议 / PENDING_POLICY_PARAM。
仅供辅助复盘，不作为最终审计结论。结果是模拟值，不能证明线上实际丢失记录。

## 使用示例

在技能目录下使用 Python 3.10+ 标准库运行。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 使含 CRITICAL 的报告返回 2，演示即为此情形。
其余成功报告返回 0，含仅 WARNING 的报告。输入或参数错误返回 1，错误写入标准错误。
`-h` 或 `--help` 显示帮助。

示例 sample.json（UTF-8，可含 BOM）

```json
{
  "partitions": ["A", "B"],
  "lag": "2",
  "window_width": 10,
  "events": [
    {"id": "a", "partition": "A", "event_time": 25},
    {"id": "b", "partition": "B", "event_time": 22},
    {"id": "c", "partition": "A", "event_time": 19},
    {"id": "d", "partition": "B", "event_time": 20}
  ]
}
```

第二条后水位线为 20。事件 c 的窗口终点为 20，事件 d 的窗口终点为 30。
最终接收 3 条，迟到丢弃 1 条，跳过 0 条，丢弃率 25.00%，严格模式返回 0。
内置演示另外加入未知分区 X 的一条事件。

## 输入约束

仅允许示例中的字段，全部必填，各层禁止重复键。

- partitions 为非空活跃分区 ID 数组，分区唯一且固定，无空闲剔除。
- events 为非空事件对象数组，数组顺序即到达顺序。id 全局唯一，partition 为分区 ID。
  ID 为区分大小写的非空字符串，禁止首尾空白、C0、DEL、C1、行及段分隔符和孤立代理码位。
- lag、window_width、event_time 分别为滞后量、窗宽和事件时间，使用相同单位。
  接受非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 36 位，可带 1 至 12 位小数。
  仅 ASCII 数字，负零归零。拒绝指数、布尔值、非有限数、空白及正号。

## 判定与边界

按到达顺序先判定，再更新。事件时间允许回退。同一分区取历史最大值。
所有活跃分区到齐后，水位线为各分区最大值中的最小值减 lag，可为负。
窗口以零为原点，左闭右开，终点 E = t − (t mod window_width) + window_width。
事件恰在边界时进入下一窗口。W 表示本条到达前的水位线。

|条件|结果|
|---|---|
|未知分区|CRITICAL UNKNOWN_PARTITION，SKIPPED，不改变状态|
|窗宽等于零|全局 CRITICAL ZERO_WIDTH，全部 SKIPPED，已知分区照常更新最大值和水位线|
|已知分区且正窗宽，W 未初始化或 E > W|ACCEPTED|
|已知分区且正窗宽，E = W 或 E < W|WARNING LATE_DROP|

两个严重告警可并存。无额外宽限期、重开窗口、末尾强制推进或自动排序。

## JSON 输出

|字段|类型及含义|
|---|---|
|skill_id, policy, disclaimer|字符串，技能标识、拟议标记、辅助工具声明|
|lag, window_width|时间字符串|
|partition_maxima|对象，活跃分区 ID 映射到最终最大时间，未收到事件为 null|
|watermark|最终水位线，未初始化为 null|
|accepted_count, late_count, skipped_count|整数，接收、迟到丢弃、跳过条数|
|late_pct|百分数字符串，迟到数乘 100 除以接收与迟到之和，分母为零时为 null|
|trace|按到达顺序排列的明细对象数组|
|alerts|告警对象数组，无告警为空数组|

trace 每项含字符串 id、partition、event_time、status（ACCEPTED、LATE_DROP、SKIPPED），
以及 window_end（跳过时为 null）、prior_watermark、watermark（更新前后水位线，未初始化为 null）、
partition_max（更新后的当前分区最大时间，未知分区为 null）。
alerts 每项含字符串 level、code、message 及 event_id（事件 ID，全局告警为 null）。
所有时间输出为普通十进制字符串，最多 12 位小数并去尾零。百分数固定两位小数。
计算使用 Decimal，输出采用 ROUND_HALF_UP，判定前不舍入。

## Markdown 输出

报告包含参数与汇总、告警、最终分区最大值及到达顺序明细。丢弃率为 null 时显示“无可判定事件”。
告警、分区列表和明细中的 ID 对 ASCII 标点逐字符加反斜杠转义，保留非 ASCII 字符和内部空格。
例如，ID `_x_  中·文` 在 Markdown 源文中写作 `\_x\_  中·文`，JSON 中的 ID 值保持原样。

## 资源索引

- `engine.py` 提供 CLI、回放计算及中英文代码对应的中文报告。
- `test_engine.py` 在同一进程内验证回放边界、输入校验、文档示例及 CLI 的输出和退出码。
