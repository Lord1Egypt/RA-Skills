---
name: freight-laytime-despatch
display_name: "航次装卸许可时间速遣结算"
version: "1.0.0"
description: "Pool loading and discharge allowances, deduct overlapping exclusions and price positive working time saved."
description_zh: "按同一航次装卸合并许可时间核算速遣费，识别零费率与倒置区间。"
---
# 航次装卸许可时间速遣结算

适用于装卸共用许可时间、按节省的工作小时计费的单航次复核。参数口径均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不构成最终审计或结算依据。不判定停工资格、合同效力或滞期费，不推算时区与日历。

## 使用示例

在技能目录运行 Python 3.10+。将以下脱敏输入保存为 `voyage.json`。

```json
{
  "cargo_tons": 6000,
  "loading_tph": 600,
  "discharge_tph": 500,
  "despatch_per_hour": "250.25",
  "work": [
    {"id": "L", "start": 0, "end": 10},
    {"id": "D", "start": 16, "end": 28}
  ],
  "exclusions": [
    {"id": "X", "start": 2, "end": 4},
    {"id": "Y", "start": 3, "end": 5}
  ]
}
```

```bash
python -X utf8 engine.py --input voyage.json --format json --strict-exit
python -X utf8 engine.py --input voyage.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例许可 10 + 12 = 22 小时，作业 22 小时，扣除 3 小时后净用 19 小时，节省 3 小时，速遣费 750.75 元。
内置演示另含倒置扣除区间，暂停结算。`--demo` 与 `--input 路径` 必选其一。
`--format` 可选 json 或 md，默认 md。`--strict-exit` 使 CRITICAL 返回 2，否则报告返回 0，含仅 WARNING 的情形。
无效输入或参数返回 1，错误写入标准错误。

## 输入约定

UTF-8 JSON 对象，允许 BOM。所有列出的字段必填，拒绝额外字段和重复键。

|字段|含义|
|---|---|
|cargo_tons|同一批货物吨数，须大于零|
|loading_tph / discharge_tph|装货 / 卸货效率，吨每小时|
|despatch_per_hour|每节省一小时的速遣费，元|
|work|非空作业区间数组|
|exclusions|扣除区间数组，可为空|
|每项 id|全局唯一字符串，区分大小写，非空、无首尾空白、控制字符、行段分隔符或孤立代理码|
|每项 start / end|从同一航次基准时刻起算的非负小时数，左闭右开|

数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 24 位，小数部分可省略或为 1 至 12 位，仅 ASCII 数字。
拒绝负数、布尔值、指数和非有限值。负零按零处理。区间可乱序提交。

## 规则与边界

作业和扣除各自排序，合并重叠或相接区间。仅减去两组并集的交集长度。
许可小时为吨数分别除以装卸效率再相加。净作业为合并作业减实际扣除。

|条件|处理|
|---|---|
|任一效率或速遣单价为零|CRITICAL / ZERO_RATE|
|end < start|CRITICAL / INVERTED_INTERVAL，消息中的数组下标从 0 开始|
|end = start 或重复 ID|输入无效|
|净作业 < 许可|差额乘速遣单价|
|净作业 = 许可|节省与金额均为零|
|净作业 > 许可|WARNING / OVERRUN，节省与金额均为零|

## 输出约定

JSON 顶层固定含 title（标题）、policy（拟议标记）、disclaimer（辅助用途声明）、
alerts（对象数组，每项含字符串 level、code、message，无提示时为空数组）与 result。
出现 CRITICAL 时 result 为 null，否则为以下对象。Markdown 展示相同提示和结论。

|result 字段|含义|
|---|---|
|loading_hours / discharge_hours|装货 / 卸货许可小时|
|allowed_hours / work_hours|合并许可 / 合并作业小时|
|excluded_hours / used_hours|实际扣除 / 净作业小时|
|saved_hours / despatch_amount|正向节省小时 / 速遣费（元）|

结果数值均为十进制字符串。比较与计费使用未舍入值，输出按 ROUND_HALF_UP 将小时保留至 6 位、金额至 2 位，去掉小数末尾零。

## 资源索引

- `engine.py` 提供命令行、计算与报告。
- `test_engine.py` 提供标准库单元测试及独立进程验证。
