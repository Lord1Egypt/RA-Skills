---
name: hr-shift-differential
display_name: "跨夜班次津贴时段拆算"
version: "1.0.0"
description: "Split absolute-minute shifts, exclude unpaid breaks and apply the highest active premium."
description_zh: "用于跨夜排班复核、无薪休息扣除和多窗口津贴试算。"
---
# 跨夜班次津贴时段拆算

仅作津贴拆算辅助工具，不构成最终审计或发薪依据。窗口、加成比例及择高规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

Python 3.10+ 标准库。在技能目录执行，示例输入可保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input - --format md < input.json
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

第二条使用支持输入重定向的 shell。--demo 与 --input 二选一，路径为 - 时读标准输入。
--format 可选 json 或 md，默认 md。正常返回 0，输入或参数错误返回 1。
CRITICAL 默认返回 0，启用 --strict-exit 后返回 2。演示含正常跨夜班及两条重叠班次。

```json
{
  "hourly_base": "36",
  "shifts": [{"id":"S1","start":1320,"end":1560}],
  "breaks": [{"id":"B1","start":1430,"end":1460}],
  "windows": [
    {"id":"W1","start":1380,"end":1560,"rate":"0.2"},
    {"id":"W2","start":1440,"end":1500,"rate":"0.5"}
  ]
}
```

示例有薪 210 分钟，其中 60 分钟无加成、110 分钟加成 0.2、40 分钟加成 0.5，额外津贴 25.20 元。

## JSON 输入

所有字段必填，拒绝多余字段和重复键。UTF-8，允许 BOM。每次仅处理同一人的一条连续时间轴。

|字段|结构与限制|
|---|---|
|hourly_base|正数，元/小时|
|shifts|班次数组，1 至 1000 项，每项为 id、start、end|
|breaks|全局无薪休息数组，0 至 1000 项，每项为 id、start、end|
|windows|全局津贴窗口数组，0 至 1000 项，每项为 id、start、end、rate|
|id|全局唯一，区分大小写，1 至 64 位，英文字母开头，后续限英文字母、数字、下划线、短横线|
|start、end|非负整数绝对分钟，次日零点为 1440，数组顺序不限|
|rate|非负额外加成比例，0.2 表示加 20%，允许超过 1|

数值可用 JSON 数字或同形字符串，限普通十进制，整数最多 18 位，小数最多 12 位。
不接受多余前导零、正号、空白、布尔值、指数或非有限值。负零按零处理。

## 规则与边界

|条件|处理|
|---|---|
|起点 < 终点|左闭右开，按所有窗口和休息端点拆分，保留相邻同率段|
|起点 = 或 > 终点|任一类区间触发 CRITICAL INVALID_SPAN，停止全部拆算|
|后班起点 < 此前最晚终点|CRITICAL SHIFT_OVERLAP，指出与最晚结束班次的冲突，排除涉及班次|
|后班起点 = 或 > 此前最晚终点|相接或分离，无冲突|
|休息重叠或超出班次|按并集排除有交集部分|
|多窗口同时生效或同率|最高比例只计一次，无窗口时取零|

先累计各有薪段的分钟数 × 小时基数 × 加成比例，再除以 60，以 ROUND_HALF_UP 保留两位。
仅算额外津贴，不含基础工资。不推断跨日、时区、每日循环或法定标准。

## JSON 输出

|字段|类型与含义|
|---|---|
|policy、disclaimer|字符串，拟议标记与辅助工具声明|
|hourly_base|普通十进制字符串|
|alerts|数组，每项含字符串 level（CRITICAL）、code（见边界表）、message（中文说明）|
|segments|按时间排列的有薪段数组，每项含字符串 shift_id、整数 start、end、minutes 和十进制字符串 rate|
|paid_minutes|有薪分钟整数，含无加成时段|
|premium|两位小数金额字符串，单位元|

有冲突时 paid_minutes 和 premium 均为 null。仅班次重叠时仍展示无冲突班次的明细。
无有薪段且无冲突时返回空明细、0 分钟和 "0.00"。输入错误仅向标准错误输出诊断。

## 资源索引

- engine.py 提供命令行、拆算和报告。
- test_engine.py 提供标准库 unittest 测试。
