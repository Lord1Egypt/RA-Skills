---
name: airline-fare-protection
display_name: "航班双舱票价保护座位测算"
version: "1.0.0"
description: "Compute seat protection from discrete high-fare demand and flag nonunit probability totals."
description_zh: "按高票价需求尾概率逐座测算保护量，检查概率合计冲突。"
---
# 航班双舱票价保护座位测算

适用于低票价先售、高票价需求后到的单航段静态复核。保护阈值为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，须人工复核，不构成最终审计结论或放舱指令。
不预测需求，不考虑超售、退改、联程或动态调价。

## 使用示例

在仓库根目录使用 Python 3.10+。以下内容可保存为 input.json。

```json
{
  "scenarios": [{
    "id": "A",
    "high_fare": 800,
    "low_fare": "400.00",
    "capacity": 4,
    "masses": [
      {"demand": 0, "mass": "0.2"},
      {"demand": 2, "mass": 0.3},
      {"demand": 3, "mass": "0.5"}
    ]
  }]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例尾概率依次为 0.8、0.8、0.5、0，保护 2 座，低票价销售上限 2 座。
演示另含概率合计 0.9 的场景 B。

- `--demo` 和 `--input <path.json>` 必选其一。文件为 UTF-8，可带 BOM。
- `--format json|md` 默认 json。另有 `-h` 或 `--help`。
- 正常返回 0。加 `--strict-exit` 时任一 CRITICAL 返回 2，仍输出报告。
- 参数、文件或输入结构无效返回 1，错误写入标准错误，整批停止。

## JSON 输入

字段全部必填，拒绝额外字段和重复键。数值接受普通十进制 JSON 数字或字符串，
整数和小数部分各最多 40 位，字符串仅允许可选负号、ASCII 数字和可选小数部分。
拒绝布尔值、指数、空白、非有限数及负值。负零归零，整数可写成等值小数。

|路径或字段|约束|
|---|---|
|scenarios|非空场景数组，按输入顺序输出|
|id|场景内标识，批内区分大小写且唯一，1 至 64 位英文字母、数字、短横线或下划线|
|high_fare、low_fare|单位元，高票价为正且不低于低票价|
|capacity|整数 0 至 10000，技术上限用于限制逐座报告长度|
|masses|非空需求点数组，顺序不限|
|demand|高票价需求人数，非负整数，场景内唯一，可大于容量|
|mass|该需求恰好发生的概率，闭区间 [0,1]，缺省需求点视为零概率|

## 计算与边界

概率合计精确等于 1 时，对第 k 座（1 至容量）累加 demand ≥ k 的 mass，
得到尾概率。边际价值等于高票价乘尾概率。尾概率单调不增，保护座位构成连续前缀。

|条件|处理|
|---|---|
|概率合计小于或大于 1|CRITICAL，暂停该场景，不自动归一化|
|边际价值大于低票价|保护|
|边际价值等于或小于低票价|不保护|
|容量为 0 且分布有效|两项座位数均为 0|

## JSON 输出

根对象含字符串 title、policy、disclaimer 和数组 scenarios。每个场景含以下字段。

|字段|类型与含义|
|---|---|
|id、high_fare、low_fare、mass_total|标识、两档票价、概率合计，均为字符串|
|capacity|整数容量|
|protected_seats、low_fare_limit|整数保护量及容量减保护量，概率冲突时均为 null|
|seats|逐座数组，冲突或零容量时为空|
|alerts|正常为空数组，冲突时含对象，level 为 CRITICAL，code 为 NON_UNIT_MASS，message 为中文说明|

每个 seats 元素含整数 seat（从 1 开始）、字符串 tail（尾概率）、marginal_exact（精确元值）、
marginal_value（ROUND_HALF_UP 保留两位小数的元值）和布尔值 protect。仅精确值参与比较。

## 资源索引

- `engine.py` 提供离线命令行及演示。
- `test_engine.py` 提供标准库 unittest 回归测试。
