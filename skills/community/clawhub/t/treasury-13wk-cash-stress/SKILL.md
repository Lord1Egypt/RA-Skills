---
name: treasury-13wk-cash-stress
display_name: "企业司库 13 周滚动现金流预测、最低安全水位预警与银行贷款契约（Covenant）压力测试器"
version: "1.0.0"
description: "Project weekly cash, revolver usage and four loan covenant ratios under three collection scenarios."
description_zh: "按账期推演未来十三周现金收支、循环授信和贷款契约，定位资金缺口及首次越线周。"
---
# 企业司库 13 周现金压力测试

适用于周度资金计划、应收延迟推演及季末前贷款契约预检。仅供司库规划辅助，不构成正式审计、偿付能力认定或最终契约结论。无银行对账功能。
安全水位、情景、授信假设、契约阈值及下述判断口径均为**拟议 / PENDING_POLICY_PARAM**，须以实际协议复核。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 input.json 或通过标准输入传入。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
```

`--demo` 与 `--input 路径` 必选其一。仅当 `--input` 的原始参数恰为 `-` 时读取标准输入。支持 UTF-8 及 BOM。
`--input ./-` 和指向同一文件的绝对路径均读取名为 `-` 的文件，忽略标准输入。文件读取失败时返回 1。
`--format json|md` 默认 md。`--demo`、`--input`、`--format`、`--strict-exit` 各限用一次，即使值相同也拒绝重复。
成功返回 0，输入或参数错误返回 1 并写标准错误。
启用 `--strict-exit` 后任一情景出现 CRITICAL 返回 2，仅 WARN 仍返回 0。演示严格模式返回 2。用 `-h` 或 `--help` 查看帮助。

```json
{
  "start":"2026-01-05", "opening_cash":"900.00", "floor":100,
  "limit":500, "drawn":100, "annual_rate_pct":5.2,
  "term_debt":800, "ebitda_13w":390,
  "other_assets":300, "other_liabilities":200,
  "covenants":{"max_debt_ebitda":3, "min_interest_coverage":2,
               "min_current_ratio":1, "min_dscr":1.2},
  "ar":[{"id":"A-01","invoice":"2025-12-29","terms_days":7,"amount":200}],
  "weeks":[{"week":1,"ap":60,"payroll":25,"tax":5,"rent":10,
            "capex":10,"sale":0,"borrowing":0,"principal":10,"term_interest":2}]
}
```

示例 Base 首周期末 877.90 元，压力情景首周 DSCR 越线，严格模式返回 2。

## 输入约定

根对象字段全部必填。所有对象拒绝重复键及未知字段。金额单位元，非负，最多 2 位小数。
金额、年利率及契约阈值可用 JSON 数字或定点数字串，整数部分最多 16 位，值至多 10 的 15 次方。
年利率和阈值最多 6 位小数。拒绝布尔值、指数写法及非有限数。字符串值和键名不得含 C0、DEL 或 C1 控制字符。
日期用 YYYY-MM-DD。窗口末日、合同到期日和各情景回款日均须在 0001-01-01 至 9999-12-31 内（含首尾）。

|字段|含义|
|---|---|
|start|第 1 周首日，连续 91 天含首尾，无星期限制|
|opening_cash / floor|期初可用现金 / 最低经营水位|
|limit / drawn / annual_rate_pct|循环总额度 / 期初占用（不超过额度）/ 年利率百分数 0 至 100|
|term_debt / ebitda_13w|期初非循环长期借款 / 全窗口预计 EBITDA，按周均摊|
|other_assets / other_liabilities|不含现金及所列应收的其他流动资产 / 不含循环借款及资金缺口的其他流动负债，保持不变|
|covenants|下表四个正数阈值，均为倍数|
|ar|0 至 10000 条应收，按 invoice 非递减|
|weeks|0 至 13 条计划，week 严格递增，缺周或缺少可选金额均为零|

每条 ar 必填唯一 id（1 至 48 个 ASCII 字母、数字、下划线或短横线，区分大小写，`A` 与 `a` 可共存）、
invoice（开票日不晚于窗口末日）、terms_days（0 至 365 的 JSON 整数）和正数 amount。
合同到期日为开票日加账期，不得早于 start。
每条 weeks 必填 week（1 至 13 的 JSON 整数）。可选金额为 ap 应付、payroll 工资、tax 税费、rent 租金、
capex 资本支出、sale 资产处置收入、borrowing 长贷借入、principal 长贷还本、term_interest 长贷付息。
还本不得超过期初长贷加当周借入。

## 计算与边界

Base 回款 100% 原账期，Downside 回款 80% 延迟 15 天，Severe 回款 60% 延迟 30 天。
每笔先按系数折减至分，开票后计入应收，按到期日加延迟天数落入对应七天。
回款日超过窗口末日但仍在有效日历内时，款项保留在应收余额。任一情景回款日超出日历则整份输入无效，返回 1。
利息和金额按 ROUND_HALF_UP 到分。周初循环占用 × 年利率百分数 ÷ 5200 为当周计提并支付的循环息。
经营净额为回款减应付、工资、税费和租金。期初加经营净额及处置收入，减资本支出，加长贷借入，减本金及两类利息。
低于水位时在剩余额度内补足，高于水位时以超额归还循环借款，等于水位不动。周末现金（含负缺口）结转下周。

|检查或阈值|口径|触发边界|
|---|---|---|
|BELOW_FLOOR|调度后现金|低于 floor 报 WARN，等于通过|
|LIQUIDITY_CLIFF|调度后现金加剩余额度|小于或等于 0 报 CRITICAL|
|max_debt_ebitda|周末长贷与循环占用合计 ÷ (4 × 全期 EBITDA)|大于上限|
|min_interest_coverage|截至该周均摊累计 EBITDA ÷ 累计两类利息|小于下限|
|min_current_ratio|(其他流动资产 + 应收余额 + 正现金) ÷ (其他流动负债 + 循环占用 + 负现金缺口绝对额)|小于下限|
|min_dscr|累计经营净额减累计资本支出后的余额 ÷ 累计长贷还本及两类利息|小于下限|

四项契约按未舍入值逐周比较，相等通过，越线报 CRITICAL。分母为零时比率为 null，
有债务且 EBITDA 为零报 CRITICAL。自期初至该周始终无债且无偿债支出时，利息保障倍数和 DSCR 不适用，不报警。
其余无定义报 WARN。DSCR 不含自愿循环还款、处置收入和融资流入。
模型不推断回款折损对 EBITDA 的影响，不处理负 EBITDA、期初逾期款、日内资金缺口或授信冻结。
滚动时更新 start、期初余额、未收发票和未来计划后重新运行。13 周末未必是自然季末。

## JSON 输出

- 根字段 title、policy、disclaimer、start、assumptions（输入中的九个余额、利率与预算数值，沿用原键）、
  covenants（原四键）、critical（是否存在严重风险的布尔值）、scenarios（按上述顺序）。
- 每个情景含 name、receipt_factor（回款系数）、delay_days（整数天）、weeks（13 行）。
- 每行含 week（整数）、end（周末日期）、opening、receipts、输入 weeks 的全部九个金额键、
  operating_net、revolver_interest、draw、repay、closing、drawn、available（剩余额度）、headroom（现金加剩余额度）、
  term_debt、ar_balance、cumulative_interest、cfads（累计可偿债现金流）、debt_service（累计偿债支出）、ratios、alerts。
- ratios 含 debt_ebitda、interest_coverage、current_ratio、dscr。金额为两位小数字符串，比率为六位小数字符串或 null，其他非整数型参数为定点字符串。
- alerts 为数组，每项含 level（WARN 或 CRITICAL）和 code（水位或耗尽代码、比率键大写，或无定义警告时在大写键后加 _UNDEFINED）。无提示为空数组。

## 资源索引

- engine.py 提供本地计算、脱敏演示及中英文键名对应的中文报告。
- test_engine.py 提供输入校验、边界、示例及命令行回归测试。
