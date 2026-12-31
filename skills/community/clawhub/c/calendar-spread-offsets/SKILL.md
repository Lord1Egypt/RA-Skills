---
name: calendar-spread-offsets
display_name: "跨期价差保证金配对核算"
version: "1.0.0"
description: "Match opposite monthly lots in priority order and reconcile spread margin, residual margin and savings."
description_zh: "按指定优先顺序配对跨月多空持仓，复核价差保证金、剩余单边保证金与节省额。"
---
# 跨期价差保证金配对核算

适用于同一品种、同一币种、同一时点的月度净持仓复核。仅作辅助核算，不构成最终审计或结算依据。
配对资格、优先顺序、费额与预警阈值均为**拟议 / PENDING_POLICY_PARAM**。不验证外部规则，不自动寻找最大节省组合。

## 使用示例

在仓库根目录执行。将下方 JSON 作为 `input.json` 提供。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "positions": [
    {"month": "2030-01", "lots": "3.00", "outright": "100.00"},
    {"month": "2030-02", "lots": -2, "outright": 110},
    {"month": "2030-03", "lots": -2, "outright": 120}
  ],
  "pairs": [
    {"near": "2030-01", "far": "2030-02", "spread": 50},
    {"near": "2030-01", "far": "2030-03", "spread": 60}
  ]
}
```

示例依次配对 2 手和 1 手，三月剩余 -1 手。原保证金 760.00 元，价差 160.00 元，剩余单边 120.00 元，合计 280.00 元，节省 480.00 元，无预警，退出 0。

`--demo` 与 `--input <path.json>` 必选其一。内置演示包含正常、WARN 和 CRITICAL 配对。
`--format json|md` 默认 md。正常输出返回 0，启用 `--strict-exit` 且存在 CRITICAL 时返回 2，仍输出完整报告。
参数或输入无效时向标准错误写入错误并返回 1。`-h` 或 `--help` 查看帮助。

## JSON 输入

UTF-8 对象，允许 BOM。以下字段全部必填，拒绝多余字段及重复键。

- `positions` 为非空对象数组。每行 `month` 为唯一月份字符串 YYYY-MM，年份 0001 至 9999，月份 01 至 12。行顺序任意。
  `lots` 为有符号整数手数，正多负空，允许零和整数值小数。`outright` 为非负单边保证金（元/手）。
- `pairs` 为按优先级从高到低排列的对象数组，允许空数组。每行 `near`、`far` 引用已列月份，近月严格早于远月，同一组合只能出现一次。
  `spread` 为非负价差保证金（元/对，每对两腿各一手）。
- 数值可用 JSON 数字或十进制字符串。仅允许可选负号、1 至 30 位 ASCII 整数数字、可选小数点及 1 至 18 位小数数字。拒绝布尔值、指数、非有限值、空白与控制字符。负零归零。

## 规则与边界

每对仅在剩余手数异号时取绝对值较小者，两腿同时向零减少相同手数。每对只计一次价差保证金。已耗尽、同向或零仓时该行配对为零。
配对前保证金为各月原手数绝对值乘单边费额之和。配对后合计为各配对手数乘价差费额之和，加各月剩余手数绝对值乘单边费额之和。节省额为配对前减配对后，可为负。

|实际配对的每对费额与两腿单边费额之和比较|预警|严格模式退出码（仅此项）|
|---|---|---|
|小于或未配对|无|0|
|等于|WARN / NO_SAVINGS|0|
|大于|CRITICAL / EXCESS_MARGIN|2|

按未舍入费额逐对判断，整体节省不抵消单对冲突。金额独立按 ROUND_HALF_UP 保留两位，合计按未舍入明细计算，显示值相加可能有尾差。

## JSON 输出

根对象含以下字段。金额均为元的两位小数字符串，手数为无小数点的整数字符串。

- `title` 技能名、`policy` 拟议标记、`disclaimer` 辅助用途声明，均为字符串。
- `matches` 按输入顺序列出所有组合，每项含 `near`、`far` 月份字符串、`matched_lots` 配对手数、`margin` 价差保证金。
- `positions` 按输入顺序列出 `month` 月份字符串、`lots` 原手数、`remaining_lots` 剩余手数、`margin` 剩余单边保证金。
- `matched_lots` 总配对手数、`gross_margin` 配对前保证金、`spread_margin` 价差保证金、`residual_margin` 剩余单边保证金、`total_margin` 配对后合计、`savings` 节省额。
- `alerts` 按配对顺序列出预警，无预警为空数组。每项含字符串 `near`、`far`、`level`、`code`、`message`（中文说明）。

## 资源索引

- `engine.py` 命令行核算与报告
- `test_engine.py` 单元测试与命令行回归
- `SKILL.md` 输入输出与规则说明
