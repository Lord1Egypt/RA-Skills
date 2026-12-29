---
name: b2b-cust-health-churn-score
display_name: "B2B 客户健康度多维量化评分、续约风险预警与交叉/增购留白（Whitespace）测算器"
version: "1.0.0"
description: "Score B2B accounts, forecast renewals by quarter and quantify seat and module opportunities."
description_zh: "按客户计算五维健康分、续约风险与席位及模块增购年收入空间。"
---
# B2B 客户健康度与续约规划

适用于客户成功团队做续约盘点、客户排序和增购规划。输入同一基准日的脱敏快照。
仅供经营分析的辅助工具，不构成最终审计结论或续约承诺。
所有权重、扣分、门槛、概率、模块清单与增购假设均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录运行。将下方 JSON 保存为 UTF-8 的 portfolio.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input portfolio.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 json。
`--strict-exit` 使存在 CRITICAL 时返回 2（演示触发），其余成功返回 0。
参数错误、输入无效或权重冲突返回 1，错误写入 stderr。用 `-h` 或 `--help` 查看帮助。

```json
{
  "as_of": "2026-01-01",
  "weights": {"usage":25,"seats":25,"support":20,"satisfaction":15,"sponsor":15},
  "modules": {"Audit":2400,"Insights":3600},
  "accounts": [
    {"id":"C","renewal":"2026-06-30","arr":"96000.00","usage_pct":88,
     "seats_pct":90,"p1":0,"p2":1,"nps":80,"sponsor_pct":85,
     "extra_seats":10,"seat_price":600,"owned":["Audit"]}
  ]
}
```

示例返回 0，健康分 88.75，Green，2026-Q2 加权续约 91200.00 元，增席 6000.00 元，模块 3600.00 元，留白合计 9600.00 元。

## JSON 输入

示例字段均必填，唯一替换项是 nps 与 csat_pct 二选一。拒绝重复键及多余字段。
数值用普通十进制数或数字字符串，整数部分最多 15 位，小数最多 2 位，拒绝科学计数、布尔值和非有限数。
金额为人民币元，百分数按 0 至 100 输入。代号区分大小写，以英文字母开头，限 1 至 40 位 ASCII 字母、数字、下划线和连字符。

|字段|约束与含义|
|---|---|
|as_of / renewal|基准日 / 续约日，YYYY-MM-DD，续约日不得早于基准日|
|weights|五项百分比权重对象，键与下表维度一致，精确合计 100.00|
|modules|全组合适用的高附着率候选模块对象，键为模块代号，值为每客户正年价，可为空对象|
|accounts|非空客户对象数组，每个客户一条|
|id / arr|唯一客户代号 / 现有正年度经常性收入|
|usage_pct / seats_pct|已核实的 DAU/MAU 百分比 / 许可席位使用率，分母无效时应先补齐数据|
|p1 / p2|未关闭的两级工单数，各为 0 至 999999999 的整数|
|nps / csat_pct|净推荐值 −100 至 100 / 满意度百分比|
|sponsor_pct|高管赞助人参与度百分制评分|
|extra_seats / seat_price|拟增席位数（与工单数同范围）/ 每席非负年价，有增席数量时年价须为正|
|owned|已购候选模块代号数组，可空，须在 modules 中且不重复|

## 确定性规则和边界

|维度或条件|处理|
|---|---|
|usage / seats / sponsor|直接使用 usage_pct / seats_pct / sponsor_pct|
|support|max(0, 100 − 25 × p1 − 10 × p2)|
|satisfaction|(nps + 100) / 2 或 csat_pct|
|健康分|五项分数各乘对应权重后求和再除以 100，分档前不舍入|
|低于 50|Red，续约概率 30%，窗口内 CRITICAL|
|50 至不足 75|Yellow，续约概率 70%，窗口内 WARN|
|75 至 100|Green，续约概率 95%，无预警|
|剩余 0 至 90 天|含两端，超过 90 天保留分档和预测，无预警|
|Green 且席位使用率 ≥ 85%|拟增席位数 × 每席年价，否则增席金额为零|
|所有 Green|另加全部未购候选模块年价，与席位门槛独立，其他档无留白|

单户加权续约为 ARR × 档位概率，按 ROUND_HALF_UP 舍入到分后汇总。缺口为 ARR 减加权续约。
风险 ARR 取所有红黄档全额，包含窗口外客户。留白不计入续约预测。
这是时点分档，无法推断历史下降趋势，未校准真实概率，也不自动推断增席数量或模块适用性。

## JSON 输出

所有数值为普通十进制字符串，金额固定两位。Markdown 展示核心指标、风险名单、季度瀑布和客户明细。

- title、policy、disclaimer、as_of 为标题、拟议标记、免责声明和基准日。
- weights 为输入权重，renewal_pct 为 Red、Yellow、Green 概率百分数对象。
  red_below、green_from、window_days、seats_from、p1_penalty、p2_penalty 依次为红档上界（不含）、绿档起点、窗口天数、增席门槛、两级单笔扣分。
- totals 为七项金额对象。arr、at_risk_arr、forecast_arr、gap_arr、seat_arr、module_arr、expansion_arr
  依次为现有、风险、加权续约、缺口、增席、模块和增席加模块的年度金额。
- waterfall 为实际出现的自然季度 quarter（YYYY-Qn）和档位 tier 的组合数组，每项另含上述七项金额，按季度和档位字符串升序。
- top10 为风险客户代号数组，按 ARR 降序，同额按续约日、代号升序，最多十户。
- accounts 按输入顺序，每项含上述七项金额和 id、renewal、quarter、days（剩余天数）、parts（与 weights 同键的维度分）、
  score、tier、alert（CRITICAL、WARN 或 null）、missing（可增购模块代号升序数组，非绿档为空）。

## 资源索引

- `engine.py` 提供本地 CLI、脱敏演示与计算逻辑。
- `test_engine.py` 提供标准库回归测试，在技能目录运行 `python -X utf8 -m unittest discover -s . -p "test_*.py" -v`。
