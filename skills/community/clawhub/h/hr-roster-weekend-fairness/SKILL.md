---
name: hr-roster-weekend-fairness
display_name: "轮班周末负担公平性核算"
version: "1.0.0"
description: "Compare FTE-adjusted weekend hours, compute Gini and rank excess above the median."
description_zh: "按日权重和全职当量核算周末负担，用基尼系数和中位数超额排名辅助排班复核。"
---
# 轮班周末负担公平性核算

适用于同一统计期的排班复盘。仅供排班复核辅助使用，不构成最终审计结论。
不推断节假日调休、实际出勤或劳动合规性。调用方须提供完整的脱敏名册和工时。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input roster.json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一，路径 `-` 表示标准输入。输入为 UTF-8 JSON。
`--format json|md` 默认 json。有效报告默认退出 0，使用 `--strict-exit` 时 CRITICAL 退出 2、OK 退出 0。
输入或参数错误退出 1，诊断写入标准错误。内置示例触发 CRITICAL。

将以下内容保存为 `roster.json`。

```json
{
  "daily_weights": {"2026-01-03": 1, "2026-01-04": "1.5"},
  "workers": [
    {"id": "A", "fte": 1, "days": []},
    {"id": "B", "fte": 1, "days": [{"date": "2026-01-03", "hours": 4}]},
    {"id": "C", "fte": "0.5", "days": [{"date": "2026-01-04", "hours": 4}]}
  ],
  "gini_limit": "0.5"
}
```

标准化工时依次为 0、4、12。中位数为 4，仅 C 超出 8 小时。基尼系数 0.5 等于上限，返回 OK。

## 输入及边界

对象拒绝重复键和未知字段。除上限外均必填。数值接受普通十进制 JSON 数字或数字字符串，
整数部分 1 至 24 位，小数部分可省略或为 1 至 12 位，均使用 ASCII 数字。数字和数字字符串均拒绝科学计数法（e/E）。
拒绝布尔、非有限数、数值内的空白和正号。负零按零处理。字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后的这些字符。

|字段|类型与规则|
|---|---|
|daily_weights|对象，键为真实周六或周日 YYYY-MM-DD，值为正权重。每个上报日期均须覆盖，全部无记录时可为空|
|workers|非空员工对象数组，含零工时人员|
|workers[].id|唯一非空字符串，仅 Unicode 字母、数字、下划线、点、短横线，区分大小写|
|workers[].fte|全职当量，大于 0|
|workers[].days|按日期严格递增的数组，可为空。同一员工同日仅一行|
|days[].date|周末日期，格式同权重键|
|days[].hours|当日小时数，0 至 24，含端点|
|gini_limit|可选，0 至 1，含端点，默认 0.30。默认与自定义上限均为拟议 / PENDING_POLICY_PARAM|

## 计算与输出

个人加权工时为每日工时乘当天权重后求和，除以个人 FTE 得到标准化工时 x。
按全员计算中位数，偶数人取中间两项均值。基尼系数为所有有序对 |xᵢ − xⱼ| 之和除以
2 × 人数 × 标准化工时之和。按交叉相乘比较标准化工时，降序排列后，以 n 表示人数、i 从 0 开始，
无序对差值和为 ∑(n − 1 − 2i) × xᵢ。将它除以 n × ∑xᵢ 即得基尼系数。
计算两项和时分组合并非零项的分子和公分母。零工时员工参与人数、排序和中位数计算，无须将其 FTE 连乘。

|条件|结果|
|---|---|
|全部为零（含全员无记录）|基尼系数和中位数均为 0，状态 OK，排名为空，保留全员明细|
|基尼系数低于或等于上限|OK|
|基尼系数高于上限|CRITICAL|
|个人负担低于或等于中位数|不进入排名|
|个人负担高于中位数|按超额降序，平局按 ID Unicode 码点升序|

JSON 输出为对象。除人数为整数外，所有数值为定点字符串，展示时用 Decimal ROUND_HALF_UP 保留最多 12 位小数并去尾零。判断和排序使用未舍入值，微小正超额可能显示为 0。
JSON 保留原始员工 ID。Markdown 在明细表和排名中均用行内代码显示 ID，确保 `__C__` 与 `C` 可区分。两种格式均含拟议标记和辅助工具声明。

|字段|含义|
|---|---|
|policy、disclaimer|拟议 / PENDING_POLICY_PARAM 标记与辅助工具声明，均为字符串|
|status、gini_limit|状态字符串 OK 或 CRITICAL、实际采用的基尼上限|
|worker_count、gini、median|人数、基尼系数、标准化工时中位数|
|workers|按 ID 升序的对象数组，每项含 id、fte、weighted_hours（加权工时）、normalized_hours（标准化工时）|
|ranking|对象数组，每项含 id、excess（标准化工时减中位数），数组顺序即名次|

## 资源索引

- `engine.py` 提供命令行、校验、计算及中文报告。
- `test_engine.py` 提供边界、示例和命令行回归测试。
