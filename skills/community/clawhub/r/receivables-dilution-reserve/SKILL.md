---
name: receivables-dilution-reserve
display_name: "应收池稀释准备金测算"
version: "1.0.1"
description: "Estimate a dilution reserve rate from matched monthly credits and lagged sales, stress multiple, horizon sales and pool balance."
description_zh: "计算月度稀释率、压力稀释率及应收池准备金率，提示零销售额、空池与全零贷项。"
---
# 应收池稀释准备金测算

适用于复核应收池稀释风险和比较压力情景。仅作辅助测算，不构成最终审计结论或计提指令。
压力倍数及未确认政策参数均为 **拟议 / PENDING_POLICY_PARAM**，无内置政策阈值。
使用方须自行确认滞后匹配、币种、金额单位和观察窗口。工具不补齐缺月，不核验凭证。

## 使用示例

在仓库根目录运行，Python 3.10+，仅需标准库。将下方 JSON 保存为 `input.json`。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
正常和仅 WARNING 返回 0。CRITICAL 默认返回 0，启用 `--strict-exit` 后返回 2。
演示含零销售额，严格模式返回 2。参数或输入无效返回 1，错误写入标准错误流。

```json
{
  "months": [
    {"month": "2025-01", "credits": "100", "lagged_sales": "10000"},
    {"month": "2025-02", "credits": 600, "lagged_sales": 20000}
  ],
  "stress_multiple": "2",
  "horizon_sales": 15000,
  "pool_balance": 30000
}
```

示例月均 0.02，峰值 0.03，峰均比 1.5，波动项 0.015，压力稀释率 0.055，
窗口销售额与池余额之比 0.5，输出 `reserve_rate` 为 `"0.02750000"`（2.75%），无预警。

## 输入约定

UTF-8 JSON 对象，可带 BOM。示例列出全部字段，均必填，禁止重复键或多余字段。

- `months` 为非空数组。每行的 `month` 为唯一年月标识，按 YYYY-MM 严格递增，
  从 0001-01 到 9999-12，最多 119988 个月，可跳月。
  `credits` 为当月贷项金额，`lagged_sales` 为已匹配的滞后销售额。
- `stress_multiple` 为压力倍数，`horizon_sales` 为窗口销售额，`pool_balance` 为应收池余额。
- 数值为非负十进制 JSON 数或数字字符串，整数部分 1 至 30 位，可带 1 至 18 位小数。
  数字限 0 至 9，数字字符串可有前导零。负零归零。拒绝布尔值、非有限数、前导加号，
  JSON 数和数字字符串均禁止指数写法。年月和数字字符串内禁止空白及控制字符
  （C0、DEL、C1）。JSON 结构间允许标准 JSON 空白。

## 算法与边界

每月稀释率为贷项除以匹配销售额。取各月等权算术均值 M 和最大值 P。
波动项 V = (P − M) × (P / M)。压力稀释率 S = 压力倍数 × M + V。
准备金率 = S × (窗口销售额 / 应收池余额)。以未舍入值计算，不封顶。

使用 Decimal 保存分子和分母，非零月度比率两两通分相加，同分母直接相加。
零贷项月的匹配销售额为正时，该月仍计入均值的月份数。按月数同步设置计算精度和指数范围，
支持整个年月区间。仅在输出时用整除截取到小数第九位，再按 ROUND_HALF_UP 保留八位。

|条件|结果|
|---|---|
|任何数值小于零、月份重复或倒序|输入无效|
|任一匹配销售额等于零，包括贷项也为零|每个异常月报 CRITICAL ZERO_SALES，该月稀释率和整组稀释指标、准备金率为空，不剔除异常月重算|
|池余额等于零|独立报 CRITICAL EMPTY_POOL，窗口比和准备金率为空|
|匹配销售额均大于零且全部贷项为零|WARNING ALL_ZERO_CREDITS，峰均比为空，波动项和压力稀释率为零，池有效时准备金率为零|
|M 大于零且 P 等于 M 或大于 M|波动项分别为零或正值|
|分母有效且窗口销售额等于零|准备金率为零|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、政策标记和辅助测算声明字符串。
- `stress_multiple`、`horizon_sales`、`pool_balance` 为规范化十进制字符串，去除小数尾零。
- `months` 数组按输入顺序返回 `month`、规范化的 `credits` 和 `lagged_sales`、月稀释率 `dilution_rate`。
- `mean_rate`、`peak_rate`、`peak_to_mean`、`volatility_rate`、`stressed_rate`、
  `horizon_ratio`、`reserve_rate` 依次为 M、P、峰均比、V、S、窗口比和准备金率。
  所有比率均为八位小数字符串，按 ROUND_HALF_UP 舍入，1 表示 100%。不可用时返回 null，Markdown 显示 —。
- `alerts` 为数组，每项含字符串 `level`、`code`、`message`，无预警时为空数组。

## 资源索引

- `engine.py` 提供命令行、测算及报告。
- `test_engine.py` 提供边界、长序列、文档示例和命令行回归测试。测试在当前进程中调用
  命令行入口，使用内存模拟输入文件，不创建临时目录、输入文件或子进程。
