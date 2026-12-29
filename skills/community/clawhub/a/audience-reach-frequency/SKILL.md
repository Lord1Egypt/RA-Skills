---
name: audience-reach-frequency
display_name: "跨渠道广告去重触达与频次核算"
version: "1.0.0"
description: "Compute deduplicated reach, frequency distribution, reach lost per omitted channel and excess impressions from disjoint audience cells."
description_zh: "按互斥人群分组核算去重触达人数、频次分布、单渠道移除损失及超限曝光。"
---
# 跨渠道广告去重触达与频次核算

适用于同一统计期内的广告投放复盘、渠道取舍和频控检查。仅作辅助核算，不构成最终审计结论。
输入方须保证各组人员互不重叠，组内每人在各渠道的曝光向量相同。工具无法核实身份、跨组重叠或投放真实性。请使用脱敏标识。

## 使用示例

在技能目录下用 Python 3.10+ 运行，无第三方依赖。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

```json
{
  "cap_k": 3,
  "cells": [
    {"cell_id": "未曝光", "headcount": 20, "exposures": {"甲": 0, "乙": 0}},
    {"cell_id": "仅甲", "headcount": 60, "exposures": {"甲": 2}},
    {"cell_id": "仅乙", "headcount": 30, "exposures": {"乙": 3}},
    {"cell_id": "交叉", "headcount": 40, "exposures": {"甲": 2, "乙": 3}}
  ]
}
```

示例与内置演示一致。去重触达 130 人，移除甲损失 60 人，移除乙损失 30 人。交叉组每人超出 2 次，共超限 80 次。第一条命令返回 2，第二条返回 0。

- `--demo` 和 `--input <path.json>` 必选其一。文件为 UTF-8，可带 BOM。
- `--format json|md` 默认 json。成功时报告写入标准输出。
- `--strict-exit` 使 CRITICAL 返回 2。其他有效结果返回 0。输入或参数无效时向标准错误输出错误并返回 1。

## 输入结构

所有字段必填，拒绝额外字段和重复对象键。

|字段|类型和含义|
|---|---|
|cap_k|计数，每人跨渠道合计曝光上限 K，无默认值，拟议 / PENDING_POLICY_PARAM|
|cells|非空对象数组，每项为一个互斥分组|
|cells[].cell_id|唯一分组标识，按字符串精确比较|
|cells[].headcount|计数，组内人数|
|cells[].exposures|非空对象，键为渠道名，值为该组每人在此渠道的曝光次数。未列渠道视为零|

标识和渠道名须为非空字符串，区分大小写，禁止首尾空白、C0、DEL、C1、行分隔符、段分隔符和孤立代理码位。
计数为非负整数，可用 JSON 数字或十进制字符串（可带负号，至少一位 ASCII 数字，可附小数点及全零小数部分）。
去除前导零后整数部分最多 40 位。负零归零。拒绝布尔值、科学计数法、非有限数和非整数。使用 Decimal 和 ROUND_HALF_UP，整数运算无舍入损失。

## 规则与边界

每组人数为 n，每人总频次 F 为各渠道次数之和。按 F 累加人数，仅保留人数为正的桶。
去重触达为 F > 0 的桶人数之和。逐一移除渠道时，其余曝光不变，仅该渠道有正曝光的组计入该渠道损失。
超限曝光合计为各组 n × max(F − K, 0) 之和，不影响原始触达。

|条件|该组超限次数|是否触发 CRITICAL|
|---|---:|---|
|F < K|0|否|
|F = K|0|否|
|F > K 且 n > 0|n × (F − K)|是|
|n = 0|0|否|

## JSON 输出

所有计数均为无小数部分的十进制字符串。

|字段|含义|
|---|---|
|title / policy / disclaimer|技能标题、上限标记“拟议 / PENDING_POLICY_PARAM”、辅助工具声明，均为字符串|
|cap_k / reach / excess_impressions|上限、去重触达人数、超限曝光总次数|
|status|超限总次数为正时为 CRITICAL，否则为 OK|
|cells|按输入顺序的对象数组，每项含 cell_id（原标识）、headcount（人数）、frequency（每人总频次）、excess_impressions（组超限次数）|
|histogram|对象，频次字符串映射到人数，按频次升序，含有人的零频桶。总人数为零时为空对象|
|reach_lost|对象，所有出现过的渠道名映射到逐一移除时损失的人数，按渠道名排序|

## 资源索引

- `engine.py` 提供 CLI、内置演示、核算及报告。
- `test_engine.py` 提供标准库 unittest 测试。
