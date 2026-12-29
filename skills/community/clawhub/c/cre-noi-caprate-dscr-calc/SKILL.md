---
name: cre-noi-caprate-dscr-calc
display_name: "商业地产/产业园 NOI 净营运收入、资本化率（Cap Rate）、DSCR 偿债覆盖与投资承销核算器"
version: "1.0.0"
description: "Underwrite annual property cash flows, size debt and stress exit returns using Decimal."
description_zh: "从租约表测算商业地产收购收益、贷款约束及退出风险，输出中文报告或 JSON。"
---
# 商业地产收购承销

适用于商业物业、写字楼、物流仓储及产业园的业主收购测算。仅作辅助测算，不构成投资建议或最终审计结论。不处理承租人 IFRS 16 核算。

## 使用示例

在技能目录用 Python 3.10+ 运行。以下 JSON 可保存为 UTF-8 的 `case.json`。

```json
{
  "leases": [
    {"id": "L1", "annual_rent": 800000, "reimbursement": 40000},
    {"id": "L2", "annual_rent": 200000, "reimbursement": 10000}
  ],
  "vacancy_credit_loss": 50000,
  "expenses": {"tax": 80000, "insurance": 20000, "management": 40000, "cam": 40000, "reserves": 20000},
  "price": 10000000,
  "cap_pct": "8.00",
  "loan": 6000000,
  "interest_pct": 5,
  "term_years": 20,
  "hold_years": 5,
  "noi_growth_pct": 2,
  "exit_cap_pct": 8
}
```

```bash
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例文件首年 EGI 为 1000000.00 元，NOI 为 800000.00 元，LTV 为 60.000000%，严格模式返回 0。内置演示同时触发两条红线，严格模式返回 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`--strict-exit` 可选，启用后任一 CRITICAL 返回 2，正常或仅 WARNING 返回 0。未启用时有效报告均返回 0。输入或参数错误写入标准错误并返回 1。`-h` 或 `--help` 查看用法。

## 输入约束

所有字段如示例，逐层必填，拒绝额外字段、重复键及布尔数值。金额和百分数可用普通十进制 JSON 数字或数字字符串，禁止指数、空格、正号及多余前导零。金额为元，范围 0 至 10^15，最多两位小数。百分数最多六位小数，5 表示 5%。

|字段|含义与边界|
|---|---|
|leases|1 至 1000 条首年租约。id 为区分大小写的唯一字符串，限 1 至 40 个英文字母、数字、下划线或连字符。annual_rent 为全年潜在租金，reimbursement 为全年费用补偿|
|vacancy_credit_loss|全年空置及坏账损失额，至多为租金与补偿之和|
|expenses|年度 tax 税费、insurance 保险、management 管理费、cam 公共区域维护费、reserves 储备金|
|price、loan|买价必须为正，贷款可为零且须小于买价|
|cap_pct、exit_cap_pct|初始估值和基准退出资本化率，均大于 0 且不超过 100|
|interest_pct、noi_growth_pct|固定年利率 0 至 100，年度 NOI 增长率 −100 至 100|
|hold_years、term_years|JSON 整数，1 ≤ 持有年数 ≤ 摊还年数 ≤ 50，零贷款也需填写|

## 计算与输出

JSON 顶层固定含 title、disclaimer、policy、min_dscr、max_ltv_pct、operating、debt、year1_coc_pct、years、forward_noi、scenarios、alerts。金额字符串固定两位小数，百分数和倍数字符串固定六位，使用 Decimal 与 ROUND_HALF_UP。year、shock_bps 为整数。无法定义的指标为 null，中文报告显示“不适用”。

- operating 内 gpr 汇总租金，reimbursements 汇总补偿，减 vacancy_credit_loss 得 egi。opex 合计五项费用，expense_ratio_pct 为 opex / egi 的百分数，egi 为零时为空。noi = egi − opex。entry_cap_pct 为 NOI / 买价的百分数，cap_pct 回显估值率，implied_value 为 NOI 除以该率，NOI 非正时为空。
- debt 内 price、loan 为买价与贷款，equity 为差额。每年末等额本息，年利率小数为 r，期数为 n，年偿付系数 k = r(1+r)^n / ((1+r)^n − 1)，零利率取 1/n。annual_service = loan × k。ltv_pct 按贷款 / 买价，debt_yield_pct 按 NOI / 贷款，dscr 按 NOI / 年偿付额。无贷款时后两项为空。max_loan 为买价 × 75% 与非负首年 NOI / (1.25 × k) 的较小值，向下取至分以确保满足拟议约束。
- years 从第 1 年到持有期末，每行 year、noi、equity_cash（NOI 减年偿付额）、balance（还款后余额）。NOI 从第二年起按增长率逐年舍入至分，forward_noi 为退出次年 NOI。债务与回报按未展示舍入的值计算。year1_coc_pct 是首年出售前权益现金流 / 初始权益的百分数。
- scenarios 依次含 shock_bps 为 0、50、100 的三行。exit_cap_pct 为基准加冲击，每 100 bps 加一个百分点。sale_price 为 forward_noi 除以情景退出率，net_sale_equity 再扣剩余贷款。退出次年 NOI 非正时售价及后续指标均为空。
- equity_multiple 为正权益回款合计 / 全部负权益投入绝对值，按年度净额统计，含期初及追加投入。unlevered_irr_pct 从负买价、各年 NOI、末年另加售价求解。levered_irr_pct 从负初始权益、各年 equity_cash、末年另加偿债后净售款求解。按年末现金流用 Decimal 二分法求大于 −100% 的 IRR，无正回款或多次变号时留空。
- alerts 为含 level、code、message 的数组，无提示时为空。policy 为“拟议 / PENDING_POLICY_PARAM”，min_dscr 和 max_ltv_pct 均是拟议参数。仅审查收购时 LTV 与首年 DSCR，按舍入前交叉乘积判断。

|拟议指标|小于阈值|等于阈值|大于阈值|
|---|---|---|---|
|DSCR 1.25 倍|CRITICAL DSCR_LOW|通过|通过|
|LTV 75%|通过|通过|CRITICAL LTV_HIGH|

WARNING 代码为 NOI_NONPOSITIVE（首年 NOI 非正）、NO_EXIT_VALUE（退出次年 NOI 非正）、IRR_UNDEFINED（可估值但部分杠杆 IRR 不可用）。无贷款不审查 DSCR。租金与补偿须自行年化，避免重复扣空置。模型不另计交易费、所得税、改造支出、再融资或逐租约续租变化。

## 资源索引

- `engine.py` 提供离线计算、脱敏演示和报告。
- `test_engine.py` 提供边界、文档示例和命令行测试。
