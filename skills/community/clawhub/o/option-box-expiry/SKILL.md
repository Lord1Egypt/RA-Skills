---
name: option-box-expiry
display_name: "期权盒式组合到期损益核验"
version: "1.0.0"
description: "Check four signed option payoffs against the strike width and compute expiry P&L after premiums and fees."
description_zh: "逐腿核对多头盒式组合的到期内在价值、开仓净成本和扣费损益，识别跨到期日及行权价顺序冲突。"
---
# 期权盒式组合到期损益核验

适用于复算同标的、同币种、同一结算口径、每腿各一份的多头盒式组合。
仅作辅助核验，须人工复核，不构成最终审计结论或投资建议。
政策参数统一标记为 **拟议 / PENDING_POLICY_PARAM**。当前无可调风险阈值。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 `box.json`。

```bash
python -X utf8 scripts/engine.py --input box.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`-h` 或 `--help` 查看帮助。正常返回 0，输入错误写入标准错误并返回 1。
加 `--strict-exit` 时任一 CRITICAL 在输出完整报告后返回 2，无严重告警返回 0。
演示含正常组合 BOX-A 与跨到期日组合 BOX-B，上述三条命令依次返回 0、0、2。

```json
{
  "boxes": [{
    "id": "BOX-A",
    "low": 100, "high": 110, "spot": 106, "multiplier": 100, "fees": 3,
    "legs": {
      "long_low_call":   {"premium": "7.2", "expiry": "2028-06-16"},
      "short_high_call": {"premium": "1.8", "expiry": "2028-06-16"},
      "long_high_put":   {"premium": "5.6", "expiry": "2028-06-16"},
      "short_low_put":   {"premium": "1.2", "expiry": "2028-06-16"}
    }
  }]
}
```

示例单位内在价值依次为 6、0、4、0，行权价差为 10。
单位净成本为 7.2 − 1.8 + 5.6 − 1.2 = 9.8，净损益为 1000 − 980 − 3 = 17。

## 输入约定

UTF-8 JSON（可带 BOM）。各层字段与示例完全一致，缺项、多项或重复键均拒绝。
根对象的 `boxes` 为非空数组。每个组合包含以下字段。

|字段|要求|
|---|---|
|id|批内唯一，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|low、high|正行权价，分别对应低、高档|
|spot|非负到期结算标的价|
|multiplier|正整数合约乘数，可写成 100.00|
|fees|非负整组费用总额，与给付同币种|
|legs|示例四个固定键，各含非负单位权利金 premium 与有效公历日期字符串 expiry（YYYY-MM-DD）|

数值接受普通 JSON 数字或十进制字符串，整数部分 1 至 30 位，可选小数部分 1 至 18 位，
仅用 ASCII 数字，允许负零并归零。禁用布尔值、空白、正号、指数、非有限数与控制字符。
任一格式错误使整批输入失效。

## 规则与边界

记 S 为 spot，L 为 low，H 为 high。买入记正，卖出记负，权利金成本与内在价值采用相同符号。

|腿|带符号单位内在价值|
|---|---|
|long_low_call|+max(S−L, 0)|
|short_high_call|−max(S−H, 0)|
|long_high_put|+max(H−S, 0)|
|short_low_put|−max(L−S, 0)|

|条件|处理|
|---|---|
|L = H 或 L > H|STRIKE_ORDER，停止本组结算|
|到期日不全相同|MIXED_EXPIRIES，停止本组结算，可与行权价冲突并报|
|L < H 且同日，S < L、S = L、L < S < H、S = H 或 S > H|逐腿求和，均应精确等于 H−L|
|合计与价差不等|WIDTH_MISMATCH，停止本组结算|
|净损益小于、等于或大于零|分别为亏损、持平或盈利，均不单独告警|

## JSON 输出

- 根对象含 `policy`、`disclaimer` 和按输入顺序排列的 `boxes`。
- 每组回显 `id`、`low`、`high`、`spot`、`multiplier`、`fees`。同名四腿 `legs` 各含
  `expiry`、`signed_premium`，进入内在价值计算后另含 `signed_intrinsic`。
- `alerts` 为空数组或含 `level`（CRITICAL）、`code`（见边界表）、`message` 的对象数组。
- `settlement` 在冲突时为 null，否则含下表六项。

|字段|计算|
|---|---|
|width、intrinsic_sum|H−L、四腿带符号单位内在价值合计|
|unit_cost|四腿带符号单位权利金合计|
|payout|intrinsic_sum × multiplier|
|entry_cost|unit_cost × multiplier，负值表示净收款|
|net_pnl|未舍入 payout − 未舍入 entry_cost − fees|

数值全部输出为无指数十进制字符串，去除无意义末尾小数零。仅后三项金额分别按 ROUND_HALF_UP 舍入到分。
不核实标的身份、实际履约、提前行权、资金时间价值或未输入的其他费用。

## 资源索引

- `engine.py` 提供命令行、计算及报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
