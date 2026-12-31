---
name: machining-surface-speed
display_name: "恒线速车削工时积分"
version: "1.0.0"
description: "Integrate facing time under a spindle speed cap and estimate hourly machine charges."
description_zh: "按主轴限转点拆分端面车削行程，逐刀估算切削分钟数与机时费。"
---
# 恒线速车削工时积分

适用于恒线速端面车削报价复核。仅作工时与费用估算辅助工具，不构成最终审核或机床操作指令。
限转与工时上限均为拟议 / PENDING_POLICY_PARAM。未计加减速、进退刀、装夹或换刀。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "operations": [
    {"id":"A", "outer_mm":100, "inner_mm":0, "v":"157.08", "f":"0.2",
     "rpm_cap":1000, "pi":"3.1416", "rate_per_hour":240, "max_minutes":"0.3125"}
  ]
}
```

示例分界为 50 mm，限转 0.125000 分钟，恒线速 0.187500 分钟，合计 0.312500 分钟，费用 1.25 元，退出 0。
必选且仅选 `--demo` 或 `--input 路径`。可选 `--format json|md`，默认 md。
`--strict-exit` 使 CRITICAL 返回 2（演示中 B 超限），否则正常输出返回 0。无严重预警返回 0，输入或参数错误返回 1。帮助用 `-h` 或 `--help`。

## JSON 输入

根对象仅含非空数组 `operations`，每项代表独立一刀。禁止重复键和额外字段。
数值可用 JSON 数字或普通十进制字符串，整数及可选小数部分各 1 至 36 位 ASCII 数字。
禁止空白、正号、指数、非有限值和布尔值。负零按零处理。

|字段|含义与边界|
|---|---|
|id|必填唯一字符串，区分大小写，1 至 64 个英文字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|outer_mm、inner_mm|必填外径 O 和内径 I，mm，O > 0，0 ≤ I ≤ O|
|v、f|必填正数，线速 m/min、每转进给 mm/rev|
|rpm_cap、pi|必填正数，转速上限 R（转/分）和用户提供的圆周率 p，不校准近似值|
|rate_per_hour|必填正数，元/小时|
|max_minutes|可选正数，单刀分钟上限，省略则不检查|

## 规则与边界

理论分界 T = 1000v/(pR)，实际分界 S = min(O, max(I, T))。

|条件|结果|
|---|---|
|T ≤ I|全程恒线速|
|I < T < O|外段恒线速，内段限转|
|T ≥ O|全程限转|
|I = O|零行程，工时与费用均为零|
|未舍入合计 ≤ 上限|无预警|
|未舍入合计 > 上限|CRITICAL|

限转分钟 = (S−I)/(2fR)，恒线速分钟 = p(O²−S²)/(4000fv)。
两段之和乘小时费率再除以 60 得费用。仅输出时 ROUND_HALF_UP，各项独立舍入。

## JSON 输出

- 根字段 `title`、`policy`、`disclaimer` 为标题、拟议标记和辅助声明字符串。
- `operations` 按输入顺序逐刀返回，含 `id`、`rpm_cap`、`rate_per_hour`、`max_minutes`（未设为 null）。回显数值去末尾小数零。
- 每刀另含 `transition_mm`（T）、`split_mm`（S）、`capped_minutes`、`free_minutes`、`total_minutes`（均六位小数）和 `cost`（元，两位小数）。所有数值输出为十进制字符串。
- `alerts` 为预警数组，无预警时为空。每项含字符串 `id`、`level`（CRITICAL）、`code`（TIME_LIMIT_EXCEEDED）、`message`（中文说明）。

## 资源索引

- `engine.py` 计算与命令行报告
- `test_engine.py` 边界、输入与命令行回归测试
