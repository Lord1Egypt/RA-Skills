---
name: project-line-balance
display_name: "重复施工流水节拍错位核算"
version: "1.0.0"
description: "Compute continuous crew schedules, controlling units and completion against an optional deadline."
description_zh: "按各班组逐单元工时和交接缓冲，核算连续作业的最早开工、控制单元与完工偏移。"
---
# 重复施工流水节拍错位核算

适用于多班组依次通过相同施工单元、班组进场后不能停工等待的排程。
仅供施工排程辅助核算，不构成最终审计结论。缓冲与工期参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方演示数据保存为 UTF-8 的 input.json 即可复算。

```json
{
  "unit_count": 3,
  "deadline": 14,
  "crews": [
    {"id": "甲组", "durations": [2, 5, 1], "buffer": 0},
    {"id": "乙组", "durations": [3, 1, 2], "buffer": 1},
    {"id": "丙组", "durations": [2, 2, 2], "buffer": "0.5"}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

乙组开工下界依次为 3、5、5 天，控制单元为 2 和 3。丙组由单元 1 控制，
第 8.5 天开工，第 14.5 天完工，超过拟议工期 0.5 天。以上命令依次返回 2、0、0。

必须二选一使用 `--demo` 或 `--input <path.json>`。`--format json|md` 默认 md，
`--strict-exit` 可选，`-h` 或 `--help` 显示帮助。输入或参数错误写入标准错误并返回 1。

## JSON 输入

根对象与班组对象均拒绝重复键、多余字段和缺失必填项。除 deadline 外全部必填。
数值接受非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 30 位，
可带 1 至 12 位小数，只允许 ASCII 数字，负零归零。拒绝布尔值、指数、非有限数及空白字符串。

|字段|约束|
|---|---|
|unit_count|正整数，允许等值小数|
|deadline|可选工期上限（天），省略时不判限|
|crews|非空班组数组，按工序先后排列|
|crews[].id|区分大小写且唯一，1 至 64 字符，首字符为英文字母、下划线或 U+4E00 至 U+9FFF 汉字，后续还可用 ASCII 数字及短横线|
|crews[].durations|按单元 1 至 unit_count 排列的工时数组（天），长度严格相等，允许零|
|crews[].buffer|本班组各单元相对直接前序的统一交接缓冲（天），首组必须为零|

## 规则与边界

首组从 0 开工。各单元的局部开工为本组此前工时之和，局部完工为局部开工加工时。
后续组取所有单元的“前序绝对完工 + 本组缓冲 − 本组局部开工”的最大值作为整组开工偏移，
所有取到最大值的单元均为控制单元。局部时刻加整组偏移得到绝对时刻。
相邻单元首尾相接，末组末单元完工即总工期。采用 Decimal、80 位精度、ROUND_HALF_UP，
不提前舍入。不模拟休息日、资源共享或工序重排。

|完工与拟议上限|alerts|严格退出码|
|---|---|---|
|未提供或小于|空数组|0|
|等于|WARNING / DEADLINE_REACHED|0|
|大于|CRITICAL / DEADLINE_EXCEEDED|2|

未启用严格退出时，有效输入均返回 0。

## JSON 输出

时间均为天，输出普通十进制字符串，去掉小数末尾多余的零。时刻相对项目起点。

|位置|字段与含义|
|---|---|
|根对象|policy 参数标记、disclaimer 辅助声明、unit_count 整数、completion 完工偏移、deadline 上限或 null、crews 班组数组、alerts 提示数组|
|crews[]|id 班组、buffer 交接缓冲、start 开工、finish 完工、controlling_units 控制单元整数数组（首组为空）、units 单元数组|
|units[]|unit 单元序号（整数，从 1 起）、start 开工、finish 完工|
|alerts[]|level 级别、code 代码、message 中文说明，均为字符串|

## 资源索引

- `engine.py` 提供离线核算和报告。
- `test_engine.py` 验证排程、输入边界、文档样例与命令行退出码。
