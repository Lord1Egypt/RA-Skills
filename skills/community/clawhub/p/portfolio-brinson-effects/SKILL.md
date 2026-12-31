---
name: portfolio-brinson-effects
display_name: "组合行业配置选股归因"
version: "1.0.0"
description: "Decompose single-period active return into allocation, selection and interaction using decimal arithmetic."
description_zh: "根据组合与基准的行业权重及简单收益率，拆解主动收益并核对三项效应。"
---
# 组合行业配置选股归因

适用于单期组合复盘、基准对比与行业权重偏离检查。仅作归因辅助工具，不构成最终审计结论或投资建议。

## 使用示例

在本目录运行 Python 3.10+。以下为脱敏模拟数据，可保存为 `input.json`。

```json
{
  "sectors": [
    {"id":"行业甲","portfolio_weight":0.6,"benchmark_weight":"0.5","portfolio_return":"0.12","benchmark_return":"0.08"},
    {"id":"行业乙","portfolio_weight":0.4,"benchmark_weight":"0.5","portfolio_return":"0.02","benchmark_return":"0.04"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件的组合收益为 0.08，基准收益为 0.06，配置 0.004、选股 0.01、交互 0.006，合计等于主动收益 0.02。两个行业均触发 CRITICAL。内置演示另含预警和正常行业。

- `--input <path.json>` 与 `--demo` 必选其一，`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
- 正常输出返回 0。加 `--strict-exit` 时，含 CRITICAL 返回 2，只有 WARNING 仍返回 0。参数或输入无效时向标准错误输出诊断并返回 1。

## JSON 输入

UTF-8，可带 BOM。根对象只含 `sectors` 数组（1 至 10000 项）。每项仅含下表全部字段。拒绝重复键。

|字段|约束|
|---|---|
|id|唯一行业字符串，区分大小写，1 至 64 个可打印字符，无首尾空白|
|portfolio_weight、benchmark_weight|组合与基准期初权重 p、b，分别在 [0,1]，两侧各自精确合计 1|
|portfolio_return、benchmark_return|同一期间的行业简单收益率 r、s，均 ≥ −1，零权重行业也须提供|

数值为 JSON 数字或同形十进制字符串，0.01 表示 1%。整数部分 1 至 24 位，非零整数部分无前导零，小数部分可省略或为 1 至 18 位。仅用 ASCII 数字、可选负号和小数点。禁止布尔值、非有限值及指数写法。

## 计算与边界

组合收益 P = Σpr，基准收益 B = Σbs。行业权重差 d = p − b，收益差 g = r − s。
配置 = d × (s − B)，选股 = b × g，交互 = d × g。按行业求和后用 P − B 核对三项合计。
使用 96 位 Decimal 精度，输出时才以 ROUND_HALF_UP 保留至多 18 位小数，去尾零，负零归零。显示值逐项相加可能有尾差。

行业权重偏离阈值均为 **拟议 / PENDING_POLICY_PARAM**，固定用于提示，未经确认。

|绝对权重差|提示|
|---|---|
|小于 0.05|无|
|大于等于 0.05 且小于 0.10|WARNING|
|大于等于 0.10|CRITICAL|

## JSON 输出

根对象包含以下字段，所有数值使用普通十进制字符串。

- `policy`、`warning_gap`、`critical_gap`、`disclaimer` 分别为拟议标记、两级阈值与辅助工具声明。
- `portfolio_return`、`benchmark_return`、`active_return` 为 P、B、P − B。
- `allocation`、`selection`、`interaction` 为三项汇总，`effects_total` 为三项合计，`residual` 为舍入前主动收益减三项合计。
- `sectors` 按输入顺序列出对象，每项含 `id`、`weight_gap`、`return_gap`、`allocation`、`selection`、`interaction`。
- `alerts` 按输入顺序列出触发行业，每项含 `id`、`level`（WARNING 或 CRITICAL）、带符号的 `weight_gap`，无提示时为空数组。

仅支持同币种、同口径、无空头的单期数据。使用者需核对行业映射和收益来源。本工具不验证业绩真实性，不做跨期链接。

## 资源索引

- `engine.py` 提供命令行计算和中文报告。
- `test_engine.py` 覆盖公式、边界、文档示例与退出码。
