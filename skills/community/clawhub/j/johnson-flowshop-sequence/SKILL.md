---
name: johnson-flowshop-sequence
display_name: "双机流水作业最短工期排程"
version: "1.0.0"
description: "Minimize makespan for ready jobs on two sequential machines and compare idle intervals with the input order."
description_zh: "对已就绪作业按 Johnson 规则排程，对比输入顺序的工期和两机空闲区间。"
---
# 双机流水作业最短工期排程

适用于全部作业在零时刻就绪、依次经过一机和二机的排程与交期复核。
每台机器同时只加工一个作业，两机顺序一致，允许等待，不可抢占。
不考虑换型、故障、运输、有限缓冲或不同释放时间。
仅作排程辅助工具，不构成最终审计结论或交期承诺。

## 使用示例

Python 3.10+，仅用标准库。从仓库根目录运行，将下方 JSON 保存为 `jobs.json`。

```json
{
  "jobs": [
    {"id": "C", "a": 6, "b": 1},
    {"id": "A", "a": 2, "b": "5.00"},
    {"id": "B", "a": 3, "b": 3}
  ],
  "makespan_limit": 12
}
```

```bash
python -X utf8 scripts/engine.py --input jobs.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件由 C、A、B 调为 A、B、C，工期从 16 降至 12，节省 4，提示 WARN，退出 0。
内置演示使用同样的时长，上限改为 11，触发 CRITICAL。上述两条演示命令分别退出 2、0。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 仅在 CRITICAL 时将成功退出码从 0 改为 2。
参数错误、文件无法读取、JSON 或字段无效均退出 1，错误写入标准错误流。
`-h` 或 `--help` 显示帮助。

## JSON 输入

UTF-8 对象，可带 BOM。拒绝重复键、未知字段和缺失的必填字段。

|字段|约束|
|---|---|
|jobs|必填，非空作业对象数组，数组顺序为对照组|
|jobs[].id|必填，唯一非空字符串，区分大小写，无首尾空白，禁用 C0、DEL、C1、Zl、Zp 和孤立代理码位|
|jobs[].a、jobs[].b|必填，一机和二机加工时长，全部使用同一单位|
|makespan_limit|可选，拟议 / PENDING_POLICY_PARAM 工期上限，无默认值|

时长和上限为非负普通十进制 JSON 数字或完整匹配 `-?[0-9]+(?:\.[0-9]+)?` 的非负字符串。
负零归零。拒绝布尔、空值及非有限数。数字和字符串均禁用科学计数法。
排程使用 Decimal 和 ROUND_HALF_UP，按整数位、小数位及累加进位扩展精度，计算不截位。
局部计算上下文使用当前 Decimal 实现的指数范围（`MIN_EMIN` 至 `MAX_EMAX`）。
在实现支持的精度、指数和可用内存范围内，时长与累计工期均可超过 100 万位整数。

## 规则与边界

|条件|结果|
|---|---|
|a < b 或 a = b|前组，按 a 升序|
|a > b|后组，按 b 降序|
|组内主键相等|按 id 的 Unicode 码点字典序升序|
|累计 a 大于上一作业二机结束时间|二机等待至累计 a|
|累计 a 小于或等于上一作业二机结束时间|二机直接衔接|
|无上限或输入工期 ≤ 上限|无预警|
|最短工期 ≤ 上限 < 输入工期|WARN|
|上限 < 最短工期|CRITICAL|

两机从 0 起可用。一机连续加工，二机开始时间取上述两个时刻的最大值，加 b 得结束时间。
最后一个作业的二机结束时间即工期。最优顺序可能不唯一。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，技能名、拟议 / PENDING_POLICY_PARAM 标记、辅助工具声明|
|makespan_limit|上限字符串，未设置为 null|
|baseline、optimized|分别为输入方案与优化方案对象，字段见下表|
|saved_time|输入工期减最短工期的字符串|
|alerts|数组，无预警时为空，否则含一个对象，level 为 WARN 或 CRITICAL，message 为中文提示字符串|

|方案字段|含义|
|---|---|
|order|按加工顺序排列的 id 字符串数组|
|makespan|工期|
|schedule|按 order 排列的对象数组，每项含 id、a_start、a_finish、b_start、b_finish，分别为编号及两机起止时间|
|idle_a、idle_b|各机在本方案从零至完工期间的空闲数组，每项为 [开始, 结束) 的两个端点组成的数组，合并相邻区间，省略零长度区间|

所有输出时间均为普通十进制字符串，去掉小数末尾多余的零。Markdown 按方案列出加工表与空闲区间。

## 资源索引

- `engine.py` 提供校验、排程、对比和报告。
- `test_engine.py` 提供标准库 unittest 测试。
