---
name: fx-ndf-settlement
display_name: "无本金交割汇兑差额核算"
version: "1.0.0"
description: "Calculate signed NDF cash and reconcile each booking at settlement currency precision."
description_zh: "按本币本金、合约汇率和定盘汇率核对结算币应收应付与逐笔入账差额。"
---
# 无本金交割汇兑差额核算

适用于定盘后复核无本金交割远期的结算净额。仅供辅助核算，不构成最终审计结论或付款指令。

## 使用示例

在仓库根目录执行。输入源二选一，默认输出中文 Markdown，另可用 `-h` 或 `--help` 查看帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

演示中 A 一致，B 空头方向入账相反，差额为 -1379.32。上述命令依次返回 2、0、0，第三条使用以下 UTF-8 文件 `input.json`。

```json
{
  "trades": [
    {
      "id": "A",
      "quote_unit": "local_per_settlement",
      "side": "long",
      "notional": "720000",
      "contracted_rate": "7.20",
      "fixing": "7.25",
      "booked_cash": "689.66",
      "precision": 2
    }
  ]
}
```

## JSON 输入

根对象仅含非空数组 `trades`。每笔为对象，下表各字段均必填，拒绝多余字段、重复键和重复编号。

|字段|类型及约束|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 个英文字母、数字、短横线或下划线|
|quote_unit|固定字符串 local_per_settlement，两项报价均为每单位结算币对应的本币数|
|side|字符串 long 为结算币多头，short 为空头|
|notional|本币名义本金 N，正数|
|contracted_rate|合约汇率 K，正数|
|fixing|定盘汇率 S，正数|
|booked_cash|结算币入账额，收正付负，可为零|
|precision|结算币小数位，整数值 0 至 18|

数值接受 JSON 数字或普通十进制字符串，可带前置负号，整数部分 1 至 36 位，小数部分如有则 1 至 18 位，仅限 ASCII 数字。拒绝布尔值、空白、指数和非有限值。负零按零处理。

## 规则与边界

合约折算为 N/K，定盘折算为 N/S。多头净额为 N/K − N/S，空头取反。
直接用通分式计算净额，展示的两项折算值不参与后续计算。净额和入账额分别按 precision 用 ROUND_HALF_UP 舍入后相减。

|条件|结果|
|---|---|
|S < K、S = K、S > K|多头舍入前依次为负、零、正，空头相反|
|净额绝对值低于、等于、高于半个最小单位|低于时归零，等于时远离零，高于时至少一个单位|
|核算减入账小于、等于、大于零|依次为 CRITICAL、OK、CRITICAL|
|本金或汇率非正、定盘缺失、报价单位反向|整批输入无效|

零容差核对规则标记为 **拟议 / PENDING_POLICY_PARAM**。仅校验申报的报价方向，无法识别标签正确但数值已取倒数的输入。无需联网，不核实定盘来源、合同条款或币种精度，不跨笔抵销。

## JSON 输出

根对象含 `policy`（上述规则标记字符串）、`disclaimer`（辅助工具声明字符串）、`quote_unit`（同输入）、`critical_count`（冲突笔数，整数）、`trades`（按输入顺序的数组）。
每笔包含以下字段。

|字段|类型与示例结果|
|---|---|
|id、side、precision|原编号和方向字符串、整数小数位，本例为 A、long、2|
|contracted_units、fixing_units|结算币折算金额字符串，本例为 100000.00、99310.34|
|signed_cash、booked_cash、difference|核算、入账、核算减入账金额字符串，本例为 689.66、689.66、0.00|
|status|字符串 OK 或 CRITICAL，本例为 OK|

金额字符串保留指定小数位。正常输出返回 0。启用 `--strict-exit` 且存在 CRITICAL 时返回 2。参数、文件或数据错误写入标准错误并返回 1。

## 资源索引

- `engine.py` 提供核算、脱敏演示及双格式报告。
- `test_engine.py` 覆盖边界、错误输入、文档示例和命令行行为。
