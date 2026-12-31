---
name: portfolio-drawdown-attribution
display_name: "组合回撤区间损益归因"
version: "1.0.0"
description: "Rebuild NAV from daily P&L and reconcile instrument contributions to maximum drawdown without external flows."
description_zh: "从期初净值和逐日工具损益重建净值，定位最大比例回撤并核对区间归因。"
---
# 组合回撤区间损益归因

适用于无外部资金流、同一计量单位的日终损益复核。仅作辅助分析，不构成最终审计结论或投资建议。

## 使用示例

在仓库根目录运行，Python 3.10+，仅需标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认返回 0，加 `--strict-exit` 时仅 CRITICAL 返回 2。无效输入向标准错误输出提示并返回 1。
演示先上涨、再跌至预警线，最终最大回撤 12%，严格模式返回 2。

将下例保存为 UTF-8 文件 case.json。

```json
{
  "opening_date": "2026-02-01",
  "opening_nav": "990",
  "warn_pct": 5,
  "critical_pct": "10",
  "days": [
    {"date": "2026-02-02", "pnl": {"A": 10}},
    {"date": "2026-02-03", "pnl": {"A": "-90", "B": 20}, "external_flow": 0},
    {"date": "2026-02-04", "pnl": {"A": 40}}
  ]
}
```

峰日 2026-02-02，谷日 2026-02-03，净值从 1000 降至 930。A 贡献 9 个百分点，B 抵减 2 个百分点，最大回撤 7%，状态 WARN。

## 输入约定

- 根对象必填 `opening_date`、正数 `opening_nav`、非空数组 `days`。可选 `warn_pct`、`critical_pct`，默认 5、10，均为拟议 / PENDING_POLICY_PARAM。
- 每日对象必填 `date`、非空对象 `pnl`，可选 `external_flow`，省略视为零，只接受零。日期为有效 YYYY-MM-DD 字符串，从期初起严格递增，允许跳日。
- `pnl` 的键是区分大小写的工具 ID，限 1 至 80 个 Unicode 字母数字、下划线、点或短横线。值为当日有符号损益，盈利为正，未列工具当日按零处理。所有对象拒绝重复键和未知字段。
- 数值用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，可带负号及 1 至 12 位小数，仅 ASCII 数字。不接受布尔值、指数、非有限数或空白。负零归零。

## 计算与边界

逐日净值等于前值加当日损益合计，任何净值 ≤ 0 均拒绝。仅创新高时更新峰日。
回撤率为（运行峰值 − 当日净值）÷ 运行峰值 × 100%。比较未舍入比例，相同取最早谷日。
期初参与比较，无回撤时峰谷均为期初，工具数组为空。

区间为（峰日，谷日]。各工具损失为累计损益的相反数，除以峰值再乘 100 得贡献百分点。
按原精度核对损失合计与峰谷差。比例仅在输出时按 ROUND_HALF_UP 舍入至小数点后六位，去掉末尾零。
警戒线单位为百分数，须满足 0 < warn_pct < critical_pct < 100。以下阈值均为拟议 / PENDING_POLICY_PARAM。

|未舍入最大回撤百分数 d|status|严格退出码|
|---|---|---|
|d < warn_pct|OK|0|
|warn_pct ≤ d < critical_pct|WARN|0|
|d ≥ critical_pct|CRITICAL|2|

## JSON 输出

根对象除两个数组外均为字符串，数值以普通十进制字符串表示。

- `title`、`disclaimer`、`policy` 为标题、辅助说明、拟议标记。`status`、`warn_pct`、`critical_pct` 为状态及阈值。
- `path` 含期初和每日记录，各含 `date`、`nav`、`peak_date`、`drawdown_pct`，分别为日期、净值、运行峰日和回撤百分数。
- `peak_date`、`peak_nav`、`trough_date`、`trough_nav`、`loss`、`max_drawdown_pct` 为最大回撤峰谷日期及净值、峰谷差和回撤百分数。
- `instruments` 按区间出现过的 ID 升序排列，各含 `id`、`pnl`、`loss`、`contribution_pct`，表示标识、累计损益、损失和贡献百分点。
- `total_loss` 为工具损失合计。`contribution_sum_pct` 为已显示贡献之和，另加 `rounding_gap_pct` 即显示的最大回撤百分数。

无法识别漏报的资金流、缺失损益或盘中波动。输入完整性须另行复核。

## 资源索引

- `engine.py` 计算、演示及报告入口
- `test_engine.py` 单元测试和命令行验证
