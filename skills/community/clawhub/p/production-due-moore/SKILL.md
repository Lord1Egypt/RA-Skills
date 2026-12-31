---
name: production-due-moore
display_name: "单机最少延期订单排程"
version: "1.0.0"
description: "Minimize late jobs with a shared release time using the Moore-Hodgson algorithm."
description_zh: "按交期和加工工时生成单机执行顺序、完工时刻与延期清单。"
---
# 单机最少延期订单排程

适用于单机、同时可用、连续加工、不可抢占、订单等权的排程复核。
交期及延期告警规则为拟议 / PENDING_POLICY_PARAM。仅作排程辅助工具，不构成最终审计结论或交付承诺。

## 使用示例

在技能目录使用 Python 3.10+。将以下 UTF-8 JSON 保存为 `jobs.json`，或通过标准输入传入。

```json
{
  "jobs": [
    {"id": "A", "processing_hours": "4.5", "due_hour": 5},
    {"id": "B", "processing_hours": 3, "due_hour": 6},
    {"id": "C", "processing_hours": 4, "due_hour": 7},
    {"id": "D", "processing_hours": 2, "due_hour": 8}
  ]
}
```

```text
python -X utf8 engine.py --input jobs.json --format json
python -X utf8 engine.py --input - --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例与内置演示相同。依次移除 A、C，执行 B、D、A、C，完工时刻分别为 3、5、9.5、13.5 小时，后两单延期。

`--demo` 与 `--input` 必选其一。`--format` 可选 json（默认）或 md。
成功返回 0，指定 `--strict-exit` 且有 CRITICAL 时返回 2。输入或参数错误返回 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

## 输入约定

顶层对象仅含非空数组 `jobs`。每个元素为下表所列对象，拒绝额外字段及重复键。

|字段|类型与约束|
|---|---|
|id|必填，唯一、非空的可打印字符串，首尾无空白，区分大小写|
|processing_hours|必填，加工工时，严格大于 0|
|due_hour|必填，交期时刻，不早于释放时刻|
|release_hour|可选，释放时刻，默认 0，所有订单须相等且非负|

时刻共用一个小时坐标轴。小时数接受 JSON 数字或同语法十进制字符串，整数、小数部分各最多 100 位。
拒绝指数、非有限数、布尔值、前导加号、多余前导零及空白。负零按零处理。

## 排程与边界

1. 按交期升序，再按 ID 的 Unicode 码点字典序升序排列。
2. 从共同释放时刻起，逐单加入候选序列，按下表处理。移除时从全部候选中选择加工时间最长者，并列取 ID 最大者。
3. 保留候选的原有顺序，再按移除先后追加所有移除订单。从共同释放时刻重新累计完工时刻。

|完工时刻与交期|加入候选时|最终判定|
|---|---|---|
|小于|保留|按期|
|等于|保留|按期|
|大于|移除一单|延期，每单一条 CRITICAL|

使用 Decimal 精确比较。仅输出时按 ROUND_HALF_UP 保留最多两位小数并去尾零，故显示相等时仍以 late 为准。

## JSON 输出

|字段|含义|
|---|---|
|title、policy、disclaimer|字符串，技能标题、拟议规则标记和辅助工具声明|
|release_hour|共同释放时刻，小时数字符串|
|removed_ids|按移除顺序排列的 ID 字符串数组|
|schedule|按执行顺序排列的对象数组，每项含字符串 id、processing_hours、due_hour、completion_hour（完工时刻）和布尔值 late|
|late_count|延期单数，整数|
|alerts|按执行顺序列出的延期对象数组，每项含 level（CRITICAL）、code（LATE_JOB）、id（订单 ID），均为字符串|

Markdown 展示移除顺序、逐单工时、交期、完工时刻及延期状态。
不考虑换型、停机、不同释放时刻、订单权重或工序依赖，不保证总拖期时间最短。

## 资源索引

- `engine.py` 提供命令行、输入校验、排程及报告。
- `test_engine.py` 提供标准库 unittest 测试。
