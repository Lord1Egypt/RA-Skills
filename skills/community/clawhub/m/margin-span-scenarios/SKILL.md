---
name: margin-span-scenarios
display_name: "组合情景扫描保证金核算"
version: "1.0.0"
description: "Aggregate aligned shock profits, scan weighted losses and apply short option minimums."
description_zh: "按情景汇总多空损益，核算加权扫描风险与空头最低额，可选检查资金缺口。"
---
# 组合情景扫描保证金核算

适用于已取得各合约同组冲击价差、需复核组合风险或资金覆盖的场景。
权重、空头最低额及资金比较参数均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不构成最终审计或结算依据。无内置市场规则，不定价期权，不推断合约类别或币种。

## 使用示例

在仓库根目录执行，第三条使用下方内容保存的 UTF-8 文件。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input example.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
有效报告返回 0，带 `--strict-exit` 且出现 CRITICAL 时返回 2，输入或参数错误返回 1。
演示与示例数据相同，严格模式返回 2。

```json
{
  "weights": {"上行": "1", "下行": "0.8"},
  "positions": [
    {"id": "合约A", "quantity": 3, "multiplier": 100, "short_floor": 0,
     "moves": {"上行": 4, "下行": -5}},
    {"id": "期权B", "quantity": -2, "multiplier": 100, "short_floor": 300,
     "moves": {"下行": "-1.5", "上行": 3}}
  ],
  "available_margin": 800
}
```

上行盈利 600.00，下行亏损 1200.00，加权后下行约束为 960.00，高于空头最低额 600.00。
应需保证金 960.00，可用 800.00，触发 MARGIN_SHORTFALL。

## 输入约定

根对象仅允许以下字段，除可用保证金外全部必填。所有对象禁止重复键。
数值为普通十进制 JSON 数字或同形字符串，整数部分 1 至 32 位，小数部分可省或 1 至 12 位。
仅允许 ASCII 数字、可选前置负号和小数点，禁止多余前导零、指数、布尔、空白和非有限数。负零归零。
情景名与持仓标识为 1 至 64 个 Unicode 字母、数字、下划线、点或短横线，区分大小写。

|字段|含义|
|---|---|
|weights|非空对象，情景名映射到非负权重，允许大于 1，无需归一化|
|positions|非空持仓对象数组，下列五项为每行字段|
|positions[].id|唯一持仓标识|
|positions[].quantity|有符号数量，正多负空，允许零及小数|
|positions[].multiplier|正合约乘数|
|positions[].moves|情景名映射到有符号单位价格变动，键集须与 weights 完全相同，含零权重情景|
|positions[].short_floor|每份空头期权最低金额，非负，已含乘数，非期权填零，多头和零仓忽略|
|available_margin|可选，同币种非负可用金额，省略则跳过资金比较|

## 规则与边界

每个情景按名称对齐，组合损益为各行数量 × 乘数 × 价差之和。
加权损失取零与负组合损益 × 权重的较大值。扫描风险 R 取最大加权损失。
空头最低额 F 为各行 max(0, −数量) × 单份最低额之和。应需保证金 M = max(R, F)。

|条件|结果|
|---|---|
|R > F|最大损失情景约束|
|R = F > 0|最低额与全部并列最大损失情景共同约束|
|R < F|仅最低额约束|
|R = F = 0|无约束|
|可用金额 < M|CRITICAL|
|可用金额 = M 或 > M|无预警|

全程 Decimal，比较先于舍入，输出金额按 ROUND_HALF_UP 保留两位。显示值相同仍可能存在不足一分的差额。

## JSON 输出

|字段|类型与含义|
|---|---|
|title / policy / disclaimer|字符串，标题、拟议参数标签、辅助工具声明|
|scenarios|按情景名升序的对象数组，每项含 shock 情景名、weight 原精度权重（去末尾无效小数零）、profit 组合损益、weighted_loss 加权损失，均为字符串|
|scan_risk / short_minimum / required_margin|金额字符串 R、F、M|
|worst_shocks / binding_shocks|升序字符串数组，前者为 R 正时全部最大损失情景，后者为实际约束情景，无则为空|
|floor_binding|布尔值，F 正且 F ≥ R 时为 true|
|available_margin|金额字符串，未提供为 null|
|alerts|空数组或一个对象组成的数组，含 level（CRITICAL）、code（MARGIN_SHORTFALL）、message（中文说明），均为字符串|

## 资源索引

- `engine.py` 提供 Python 3.10+ 离线命令行与内置演示。
- `test_engine.py` 提供标准库单元测试及 CLI 验证。
