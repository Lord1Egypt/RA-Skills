---
name: supply-bullwhip-gain
display_name: "供应链订货波动放大核算"
version: "1.0.0"
description: "Compute population moments and squared CV ratios, then reconcile linked order amplification."
description_zh: "按连续期需求和订货核算各层波动增益，核对上下游衔接及端点放大。"
---
# 供应链订货波动放大核算

适用于同口径、等间隔、无时滞的单条供应链。仅作辅助核算，不构成最终审计结论。
不推断因果、补齐缺期或校正季节性。调用者负责确认单位、期内汇总及序列位置。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "periods": [1, 2],
  "critical_gain": "4.00",
  "echelons": [
    {"id": "甲", "demand": [90, 110], "orders": [80, 120]},
    {"id": "乙", "demand": ["80", "120"], "orders": [95, 105]}
  ]
}
```

示例两层增益为 4 和 0.0625，连乘和端点均为 0.25，MATCH，无告警。
演示数据含超限，严格模式返回 2。

--demo 与 --input 路径必选其一。--format 可选 json 或 md（默认）。
--strict-exit 仅在出现 CRITICAL 时将成功报告的退出码从 0 改为 2。
仅 WARNING 或无告警返回 0。输入或参数错误写入标准错误并返回 1。-h / --help 显示帮助。

## 输入

UTF-8 JSON 对象，可带 BOM。所有对象拒绝重复、未知及缺失必填字段。

|字段|约束|
|---|---|
|periods|2 至 10000 个非负整数值，JSON 数字，起点自选，逐项加一|
|echelons|1 至 32 个层级对象，从下游到上游排列|
|echelons[].id|唯一字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|echelons[].demand、orders|需求、订货数组，与 periods 一一对应，数量非负|
|critical_gain|可选正数，默认 2，默认及自设阈值均为拟议 / PENDING_POLICY_PARAM|

数量和阈值接受 JSON 数字或普通十进制字符串。数字均限整数部分 1 至 24 位，
小数部分可省略或为 1 至 12 位。仅 ASCII 数字，负零归零，拒绝布尔、空值、指数及非有限数。

## 规则与边界

对每列取期数 n、合计 S、平方和 Q。均值 S/n，总体方差 (nQ−S²)/n²，
变异系数平方 CV² = (nQ−S²)/S²。层级增益为订货 CV² 除以需求 CV²。
端点使用末层订货与首层需求。按未舍入分数连乘并交叉相乘核对。

|条件|处理|
|---|---|
|增益小于、等于拟议阈值|均不触发超限|
|增益大于拟议阈值|CRITICAL / GAIN_HIGH，检查各层及多层链端点|
|需求恒定（含全零）|WARNING / CONSTANT_DEMAND，层级增益无定义|
|任一列均值为零|WARNING / ZERO_MEAN，对应 CV² 和层级增益无定义|
|各期订货量均为同一正数且需求有波动|增益为 0|
|本层订货与下一层需求任一期不等|CRITICAL / LINK_CONFLICT，报告每对首次冲突，停算整链，保留分层结果|
|连乘与端点不等|CRITICAL / GAIN_CONFLICT|
|缺期、乱序、缺值、长度不符|输入无效|

单层需求为 [90, 110] 时，需求 CV² 为 0.01。按默认阈值 2，订货 [80, 120] 的 CV² 为 0.04，
增益为 4，触发 GAIN_HIGH，严格模式返回 2。订货 [80, 80] 的 CV² 和增益均为 0，无告警，返回 0。

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记及辅助声明。periods 为整数期号数组，critical_gain 为实际采用的阈值。
- echelons 数组每项含 id、demand、orders、gain。两个序列对象各含 mean、variance、cv2。
- chain 含 linked（逐期衔接布尔值，单层为 true）、product（连乘）、endpoint（端点增益）、
  status（MATCH 一致、CONFLICT 冲突、UNDEFINED 无法核对）。中间层增益无定义时仍单算可用端点。
- alerts 数组每项含 level、code、message（中文说明），无告警为空数组。
- 阈值与计算量均为普通十进制字符串，输出按 ROUND_HALF_UP 保留最多 12 位小数，去除尾零。
  无定义或停算为 null。显示为 0 的极小值可能仍参与核算。

## 资源索引

- engine.py 提供离线 CLI 和脱敏演示。
- test_engine.py 提供标准库 unittest 回归测试。
