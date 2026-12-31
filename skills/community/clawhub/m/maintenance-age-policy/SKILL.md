---
name: maintenance-age-policy
display_name: "预防更换年龄成本率优化"
version: "1.0.0"
description: "Compare discrete age replacement policies and select the earliest minimum expected cost rate."
description_zh: "根据离散寿命分布与更换成本比较候选年龄，报告最低成本率及故障占比。"
---
# 预防更换年龄成本率优化

适用于已有离散寿命概率、计划更换成本和故障更换成本的维护方案比选。
仅作辅助测算，不构成最终审计结论或设备更换指令。

## 使用示例

在仓库根目录运行，以下输入示例保存为 input.json（UTF-8，可带 BOM）。

```json
{
  "planned_cost": 100,
  "failure_cost": 300,
  "max_failure_share": "0.15",
  "life": [
    {"age": 6, "mass": "0.2"},
    {"age": 12, "mass": "0.3"},
    {"age": 18, "mass": "0.5"}
  ],
  "cutoffs": [
    {"id": "A", "age": 4},
    {"id": "B", "age": 10},
    {"id": "C", "age": 18}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
示例与演示一致，B 在年龄 10 的期望成本为 140，期望服役期为 9.2，成本率为 15.217391，
故障占比 0.2 超过拟议上限 0.15。前两条命令退出 0，第三条退出 2。

## JSON 输入

仅接受列出的字段，禁止重复键。除上限外均必填。数值用普通十进制 JSON 数字或字符串，
整数部分 1 至 36 位，小数部分可省略或为 1 至 18 位，不接受指数、空白、布尔值或非有限数。负零归零。

|字段|规则|
|---|---|
|planned_cost / failure_cost|同一货币单位的计划 / 故障更换总成本，均非负|
|life|非空数组，元素为 age、mass 对象。mass 在 [0,1] 内，合计严格等于 1|
|cutoffs|非空数组，元素为 id、age 对象。id 为区分大小写的唯一字符串，1 至 64 个字符，限 A-Z、a-z、0-9、一至龥、下划线及短横线|
|两组 age|同一时间单位，各数组内均为严格递增正数|
|max_failure_share|可选 [0,1] 故障占比上限，拟议 / PENDING_POLICY_PARAM，省略则不检查|

## 计算与边界

对每个候选年龄 t，令 F 为寿命 x ≤ t 的概率质量之和，S = 1 − F。
期望成本 C = failure_cost × F + planned_cost × S。
期望服役期 T = Σ mass × min(x,t)，成本率为 C / T。按未舍入值交叉相乘比较。

|条件|处理|
|---|---|
|x < t 或 x = t|计故障更换，服役至 x|
|x > t|计计划更换，服役至 t|
|成本率相等|保留最早年龄|
|最优 F 小于或等于上限|无预警|
|最优 F 大于上限|CRITICAL，保留原最优方案，不按上限筛选|

假设每次更换后寿命分布相同，不计额外停机时间或折现。仅在给定候选中优化。

## JSON 输出

- title、policy、disclaimer 分别为标题、拟议 / PENDING_POLICY_PARAM 和辅助工具声明。
- max_failure_share 为上限字符串，未设置为 null。
- candidates 为按输入顺序排列的对象数组，best 为其中最优对象。各对象含 id、age、failure_share（F）、survival_share（S）、expected_cost（C）、expected_service（T）、cost_rate（C/T）。
- 数值均为普通十进制字符串，去掉小数末尾零。expected_cost、cost_rate 分别以 ROUND_HALF_UP 保留至多 2、6 位小数，其余精确输出。
- alerts 为空数组或含一个对象，level 为 CRITICAL，code 为 FAILURE_SHARE_EXCEEDED，message 为中文提示。

有效输入默认退出 0。启用 `--strict-exit` 后 CRITICAL 退出 2，无严重风险退出 0。
参数、文件或数据无效时向标准错误输出提示并退出 1。

## 资源索引

- `engine.py` 提供计算、演示与报告。
- `test_engine.py` 覆盖边界、文档示例和命令行行为。
