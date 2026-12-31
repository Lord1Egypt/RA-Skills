---
name: median-run-chart
display_name: "过程游程随机性精确检验"
version: "1.0.0"
description: "Detect clustering in ordered measurements using the exact lower tail of the runs distribution."
description_zh: "按参考中位数划分符号，剔除平值后精确检验同侧聚集。"
---
# 过程游程随机性精确检验

用于按采集顺序复核过程读数。仅作过程监测辅助工具，不构成最终审计结论。
参考中位数和下尾阈值由用户提供，均标记为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 `sample.json`。

```bash
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "median": "10.00",
  "cutoff": "0.05",
  "measurements": [
    {"id": "A", "value": 9.5},
    {"id": "B", "value": "10"},
    {"id": "C", "value": 11},
    {"id": "D", "value": 9},
    {"id": "E", "value": "10.2"}
  ]
}
```

示例剔除 1 个平值，得到 `-+-+`，4 个游程，下尾计数 6/6，
`p_value` 为 `"1.00000000"`，状态 OK。内置演示为 2/70，状态 CRITICAL。

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 json，
`--strict-exit` 使 CRITICAL 返回 2。其余成功返回 0，输入或参数错误返回 1
并向标准错误输出提示。`-h` 或 `--help` 查看帮助。

## 输入约束

UTF-8 JSON 对象，可带 BOM。以下各层字段均必填，禁止额外字段和重复键。

|字段|约束|
|---|---|
|median|参考中位数，可为负值|
|cutoff|下尾概率阈值，严格大于 0 且小于 1，无默认值|
|measurements|2 至 1000 个对象，数组顺序即观测顺序，不排序|
|measurements[].id|1 至 64 个可打印字符的唯一字符串，区分大小写，无首尾空白|
|measurements[].value|观测值，可为负值|

数值接受普通 JSON 数字或十进制字符串，最多 128 字符，使用 ASCII 数字，
可带前置负号及小数部分。拒绝布尔值、科学计数法、非有限数及空白。
负零归零。调用方负责核实采集顺序，本工具不接收时间戳。

## 规则和边界

|条件|处理|
|---|---|
|观测值小于、等于、大于中位数|依次为负号、剔除、正号，平值不切断游程|
|正号或负号缺失|输入无效|
|精确下尾概率小于或等于 cutoff|CRITICAL，建议复核聚集|
|精确下尾概率大于 cutoff|OK，未触发|

连续同号段计为一个游程。固定正负数量，假定所有符号排列等可能。
分别用整数动态规划统计每侧划分成非空段的方式数，每增加一个符号可续段或另起一段。
交替拼接两侧，偶数游程两侧段数相同，奇数游程起始侧多一段。
累计游程数不超过实测值的排列数，除以全部排列数。判定用精确交叉乘积。
仅检验下尾，不检验过度交替。未触发不能证明过程随机，也不能推断原因。

## JSON 输出

|字段|类型与含义|
|---|---|
|title, policy, disclaimer|字符串，标题、拟议参数标记、辅助工具声明|
|median, cutoff|规范化十进制字符串，去除小数末尾零|
|ties, positive, negative, runs|整数，剔除数、正号数、负号数、实测游程数|
|signs|剔除平值后的符号字符串|
|distribution|按游程数升序的对象数组，各含整数 runs（可能游程数）和 count（排列数）|
|lower_count, total_count|整数，下尾排列数、全部排列数，读取时需支持大整数|
|p_value|概率字符串，ROUND_HALF_UP 保留 8 位小数，极小概率可能显示为零|
|status, message|状态字符串 OK 或 CRITICAL，以及中文提示字符串|

## 资源索引

- `engine.py` 为 Python 3.10+ 标准库命令行引擎。
- `test_engine.py` 包含小样本穷举对照、输入校验及命令行测试。
