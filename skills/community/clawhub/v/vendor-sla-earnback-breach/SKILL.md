---
name: vendor-sla-earnback-breach
display_name: "IT 外包与云供应商 SLA 违约扣款、连续达标追回机制（Earn-Back）与慢性违约解约触发审计器"
version: "1.0.0"
description: "Audit monthly weighted SLA credits, earn-back balances and rolling termination triggers."
description_zh: "按月核对外包与云服务风险池、逐项扣款、连续全绿追回、永久失效和慢性违约。"
---
# 供应商 SLA 多月审计

用于外包对账、供应商绩效复核和解约前筛查。仅为辅助工具，非最终审计结论，不自动授权解约。
全部合同参数及判定规则均为 **拟议 / PENDING_POLICY_PARAM**，使用前须逐项核对合同。
仅处理单份合同、同一组越高越好的百分比指标。无期初余额、豁免、利息或历史补推。

## 使用示例

Python 3.10+ 标准库，在仓库根目录运行。将下方脱敏示例保存为 UTF-8 的 input.json。

```json
{
  "risk_pct": 10,
  "allocation_cap_pct": 200,
  "earnback_months": 3,
  "metrics": [
    {"id": "UP", "weight_pct": 80, "target_pct": "99.95"},
    {"id": "FAST", "weight_pct": 60, "target_pct": 98}
  ],
  "months": [
    {"month": "2025-01", "fee": 50000, "actual_pct": {"UP": 99, "FAST": 98}},
    {"month": "2025-02", "fee": 50000, "actual_pct": {"UP": "99.95", "FAST": 99}},
    {"month": "2025-03", "fee": 50000, "actual_pct": {"UP": 100, "FAST": 99}},
    {"month": "2025-04", "fee": 50000, "actual_pct": {"UP": 100, "FAST": 98}}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例 1 月扣 4000.00 元，4 月追回 4000.00 元，净扣 0.00，仅 WARN，退出 0。
--demo 与 --input 路径二选一。--format 可选 json（默认）或 md。-h 或 --help 查看帮助。
成功返回 0，启用 --strict-exit 且任一 CRITICAL 时返回 2（含演示），输入错误写入标准错误并返回 1。

## JSON 输入

对象拒绝多余或重复字段。除两个可选参数外均必填。数值可用普通十进制数或字符串，
整数部分最多 16 位，小数最多 6 位，负零归零。拒绝布尔值、指数、非有限值和空白字符串。

|字段|范围与含义|
|---|---|
|risk_pct|(0,100] 月费风险占比，10 表示 10%|
|allocation_cap_pct|可选，默认 200，(0,10000]，权重合计上限|
|earnback_months|可选，默认 3，可取 3、6、12|
|metrics|1 至 100 个对象，各含 id、weight_pct、target_pct|
|id|区分大小写的唯一脱敏代号，ASCII 字母开头，后接字母、数字或下划线，总长 1 至 32，禁用 NaN、Inf、Infinity（不分大小写）|
|weight_pct、target_pct|各为 (0,100]，分别为风险池权重及达标线|
|months|1 至 1200 个对象，各含 month、fee、actual_pct|
|month|YYYY-MM，年份 0001 至 9999，连续递增，无缺月或重复|
|fee|月费，元，(0,1000000000000000]，最多两位小数|
|actual_pct|对象，键与全部指标 ID 完全一致，值为 [0,100] 实绩|

## 规则与边界（拟议 / PENDING_POLICY_PARAM）

|条件|处理|
|---|---|
|权重和 ≤ 上限 / > 上限|正常计算 / WEIGHT_CAP 严重冲突，暂停全部结算|
|实绩 < 目标 / ≥ 目标|未达标 / 达标。任一项未达标即 SLA_MISS，每月只计一次，即使扣款舍入为零|
|未达标权重和 ≤ 100 / > 100|按各自权重扣款 / 按未达标权重比例分摊整个池|
|违约后连续全指标达标 < N / = N|继续挂账 / 第 N 月全额追回一次|
|期间任何指标再次违约|旧款永久失效，当月正扣款另建批次|
|12 月末|先判断追回，再永久核销全部未追回款，含当月新增|
|近 6 月 ≥ 3 或近 12 月 ≥ 4 个违约月|分别触发 CHRONIC_6、CHRONIC_12，低于各阈值不触发对应规则|

采用 Decimal 和 ROUND_HALF_UP。月费 × 风险占比 ÷ 100 先舍入到分得到池。
名义分配为池 × 权重 ÷ 100，独立舍入到分。实际扣款按输入顺序累计未达标权重，
以池 × 累计权重 ÷ max(100, 未达标权重和) 舍入到分后减上项累计额，尾差可能使单项与名义分配相差一分。
滚动统计含当月，跨年保留，历史不足时仅用已提供月份，每个满足阈值的月份均提示。
**自然年清零且违约当月不计入达标期，因此选 12 个月时无法追回。** 不适用于允许跨年追回的合同。

## JSON 输出

金额均为两位小数字符串，百分比和计数为普通十进制字符串（chronic 中 months 为整数）。

- policy 含 tag、risk_pct、allocation_cap_pct、weight_sum_pct、earnback_months、metrics（同输入结构）、
  chronic（规则数组，各含 months 窗长和 misses 触发月数）。disclaimer 为辅助工具声明。
- months 为月报数组。每行含 month、fee、pool（风险池）、green（全绿布尔值）、
  misses（键 "6"、"12" 的滚动违约月数）、credit（当月扣款）、earned（当月追回）、
  forfeited（当月永久失效）、pending（月末待追回）、metrics（明细数组）。
  明细含 id、actual_pct、miss（未达标布尔值）、allocation（名义分配）、credit（实际扣款）。
- ledger 为正扣款批次数组，含 origin（违约月）、amount、green_months（后续连续全绿月数）、
  status（PENDING 待追回、EARNED 已追回、REPEAT 复违失效、YEAR_END 年末失效）、closed（结清月或 null）。
- totals 含累计 credit、earned、forfeited、期末 pending 和净扣款 net。
  credit = earned + forfeited + pending，net = credit − earned。
- alerts 为数组，每项含 level（SLA_MISS 为 WARN，其余为 CRITICAL）、code（见边界表）、
  month（配置冲突为 null）。权重超限时 months、ledger 为空数组，totals 为 null。

## 资源索引

- `engine.py` 提供离线 CLI、内置模拟和中文报告。
- `test_engine.py` 覆盖参数、台账、滚动边界和 CLI。
