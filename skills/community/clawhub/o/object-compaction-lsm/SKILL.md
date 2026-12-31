---
name: object-compaction-lsm
display_name: "分层合并写放大核算"
version: "1.0.0"
description: "Calculate LSM rewrites, write amplification and projected endurance from byte counters."
description_zh: "按合并记录核算重写量、写放大和预计耐写天数，提示超额丢弃与零写入。"
---
# 分层合并写放大核算

仅作辅助测算，不构成最终审计结论或设备寿命承诺。预警分级为拟议 / PENDING_POLICY_PARAM。
适合核对同一统计窗口的 LSM 写入计数及评估稳定负载下的耐写预算。

## 使用示例

使用 Python 3.10+，在技能目录执行。将下列 UTF-8 JSON 保存为 `input.json`。

```json
{
  "logical_bytes": 1000,
  "flush_bytes": "900.00",
  "daily_logical_bytes": 2000,
  "device_endurance_bytes": 900000,
  "merges": [
    {"id": "L1", "source_bytes": 800, "overlap_bytes": 500, "discarded_bytes": 200},
    {"id": "L2", "source_bytes": 200, "overlap_bytes": 100, "discarded_bytes": 50}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例文件两行重写 1100、250 字节，合计 1350，总写入 2250，写放大 2.250000，日写入 4500.00 字节，预计 200.00 天，无预警。
内置演示另含一条超额丢弃记录，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
输入或参数无效返回 1，错误写入标准错误。正常报告默认返回 0，启用 `--strict-exit` 后含 CRITICAL 返回 2，仅 WARNING 仍返回 0。

## JSON 输入

所有字段必填，拒绝多余或重复键。字节量接受普通十进制 JSON 数字或同格式字符串，须为最多 38 位的非负整数，允许全零小数部分，负零归零。数字和字符串均禁止指数表示，另拒绝布尔、非有限数、前导加号、多余前导零及字符串内空白。编号和字节量字符串均拒绝控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码出的控制字符。

|顶层字段|含义|
|---|---|
|logical_bytes|窗口内逻辑写入字节|
|flush_bytes|窗口内刷盘写入字节|
|daily_logical_bytes|预计每日逻辑写入字节|
|device_endurance_bytes|设备剩余可写字节预算|
|merges|按输入顺序列出 0 至 10000 条合并对象，空数组表示仅刷盘|

每个合并对象含唯一且区分大小写的 `id`（1 至 64 个 ASCII 字母、数字、下划线或短横线），以及 `source_bytes`（源）、`overlap_bytes`（目标层重叠输入）、`discarded_bytes`（从两者中丢弃的总量）。

## 规则与边界

逐行重写量 = 源 + 重叠 − 丢弃。窗口总写入 = 刷盘 + 各行重写量之和。
写放大 = 窗口总写入 ÷ 窗口逻辑写入。日写入 = 日逻辑写入 × 写放大。
预计耐写天数 = 剩余可写预算 ÷ 日写入。使用 Decimal，按原始分子和分母计算，仅在输出时按 ROUND_HALF_UP 舍入。

|条件|结果|
|---|---|
|丢弃小于或等于源与重叠之和|分别重写差额或 0，零重叠、零丢弃均合法|
|丢弃大于该和|CRITICAL EXCESS_DISCARD，该行重写和五项汇总均为 null，保留其他行|
|源或刷盘为 0|WARNING ZERO_SOURCE 或 ZERO_FLUSH_BYTES，继续计算|
|窗口逻辑写入为 0|CRITICAL ZERO_LOGICAL_BYTES，倍数、日写入、天数为 null|
|窗口总写入为 0|CRITICAL ZERO_WRITES，逻辑量为正时倍数与日写入为零，天数为 null|
|日逻辑写入为 0|CRITICAL ZERO_DAILY_LOGICAL_BYTES，天数为 null|
|剩余预算为 0|CRITICAL ZERO_DEVICE_ENDURANCE_BYTES，日写入为正时为 0.00 天|

## 报告输出

JSON 明细和告警消息保留原始编号。Markdown 明细和告警中的编号均用行内代码显示，便于区分 `__A__` 和 `A`。

JSON 字段如下。

- `title`、`policy`、`disclaimer` 为标题、拟议规则标记、辅助工具声明字符串。
- 原样保留四个顶层字节字段及 `merges` 的字段名，字节计数统一为规范整数字符串。每行增加 `rewritten_bytes`。
- 五项顶层汇总为 `rewritten_bytes`（合计重写）、`total_written_bytes`（窗口总写入）、`write_amplification`（六位小数）、`daily_written_bytes` 和 `endurance_days`（各两位小数）。均为字符串，无法计算时返回 null，Markdown 显示“无法计算”。
- `alerts` 为对象数组，每项含字符串 `level`（WARNING 或 CRITICAL）、`code` 和中文 `message`，无预警时为空数组。

假设各次合并输入与丢弃使用一致的字节口径，且未来写放大保持稳定。未单独计入日志、元数据及设备内部额外写入，也不验证计数来源。

## 资源索引

- `engine.py` 提供离线 CLI、演示和报告。
- `test_engine.py` 使用标准库 unittest 在当前进程内测试 CLI，临时输入放在系统临时目录，用后自动清理。
