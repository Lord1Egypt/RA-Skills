---
name: price-sensitivity-intersections
display_name: "价格敏感度曲线交点测算"
version: "1.0.0"
description: "Compute weighted survey curves and preserve point and interval intersections."
description_zh: "按四档问卷价格和权重计算两组交点，识别零值区间及总权重冲突。"
---
# 价格敏感度曲线交点测算

适用于同一计价单位的脱敏价格调查。所有未确认价格阈值均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不构成最终审计结论或定价建议。工具不检验样本代表性，不推断市场成交价。

## 使用示例

在仓库根目录运行。可将下列内容保存为 survey.json。

```json
{
  "responses": [
    {"id":"R1","weight":"1.5","A":10,"B":12,"C":18,"D":22},
    {"id":"R2","weight":"1.5","A":14,"B":16,"C":20,"D":26}
  ],
  "declared_total_weight": 3
}
```

```text
python -X utf8 scripts/engine.py --input survey.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例合计权重 3，A_D 在 [16, 20] 重合，B_C 插值为 17，仅有 WARNING，严格模式返回 0。
演示将申报值改为 4，触发 CRITICAL，严格模式返回 2。

--demo 与 --input 路径必须二选一。--format 可选 json 或 md，默认 md。
--strict-exit 可选，启用后有 CRITICAL 返回 2。其他有效报告返回 0。
文件、参数、结构或数值无效均返回 1，错误写入标准错误。-h 或 --help 显示帮助。

## JSON 输入

UTF-8 对象，允许 BOM。禁止重复键、缺失必填项和额外字段。

- responses 必填，非空对象数组。每条必须含以下六项。
  - id 为唯一非空字符串，区分大小写，禁首尾空白、C0、DEL、C1、行分隔符、段分隔符及孤立代理码。
  - weight 为正权重。A、B、C、D 分别为过低、便宜、昂贵、过高价格，均非负且 A ≤ B ≤ C ≤ D。
- declared_total_weight 可选，正数，供明细对账。

数值接受 JSON 数字或十进制字符串，整数部分 1 至 24 位 ASCII 数字，可带负号及 1 至 12 位小数。
拒绝布尔、指数、非有限值和带空白的数值字符串。负零归零。

## 规则与边界

所有 A 至 D 报价去重后升序构成公共节点。各列独立累计符合条件的完整权重。

|比较对象|小于 p|等于 p|大于 p|
|---|---|---|---|
|A 或 B|不计|计入|计入|
|C 或 D|计入|计入|不计|

分别计算权重差 A_D = A − D 和 B_C = B − C。两者均单调不增。
若相邻节点 x、z 的差值 h > 0、y < 0，零点为 x + (z − x) × h / (h − y)。
仅一个零节点时直接取该点，连续零节点保留首尾闭区间。仅在节点间线性插值，不外推。
使用 Decimal 和 ROUND_HALF_UP，插值结果舍入至小数点后 12 位，节点与权重保留原精度。

## JSON 输出

- title、policy、disclaimer 为标题、阈值状态和辅助用途声明字符串。
- count 为样本数整数。total_weight 为明细合计，declared_total_weight 未提供时为 null。
- curve 为节点数组，每项含 price、A、B、C、D、A_D、B_C，对应价格、四列权重及两项差值。
- intersections 含 A_D、B_C 两个对象，各含 kind、low、high。kind 为 point（节点）、interpolated（插值）或 range（闭区间）。单点两端相等。
- alerts 为数组，各项含 level、code、message 三个字符串。空数组表示无提示。
  WARNING / ZERO_RANGE 表示重合区间。CRITICAL / WEIGHT_CONFLICT 表示申报总权重与明细不等，仍按明细试算。
- 除 count 和缺省的 null 外，所有数值均为去除多余小数尾零的普通十进制字符串。

## 资源索引

- engine.py 提供 Python 3.10+ 标准库命令行、演示与报告。
- test_engine.py 提供 unittest 边界、输入和命令行测试。
