---
name: lease-ifrs16-cas21-amort
display_name: "商业办公/设备租赁递增租金、免租期分摊与 IFRS 16 / CAS 21 使用权资产摊销核算器"
version: "1.0.0"
description: "Model arrears rent, index resets, lease liabilities and straight-line ROU depreciation."
description_zh: "按月或季末付款，核算免租、递增、指数调整、使用权资产折旧和直线租金差异。"
---
# 使用示例

适用于承租人编制预算、复核租赁台账及排查初始负债差异。仅供辅助核算，不构成注册会计师审计意见或最终审计结论。

在技能目录运行，Python 3.10+，仅标准库。将下列内容保存为 UTF-8 的 `lease.json`。

```json
{
  "months": 30, "frequency": "quarterly", "monthly_rent": "8000.00",
  "annual_ibr_pct": "4.8",
  "free_ranges": [{"id": "F", "start": 1, "end": 3}],
  "step": {"every_months": 24, "pct": 5},
  "index_changes": [{"id": "I", "period": 6, "pct": 2}],
  "deposit": 16000, "direct_cost": 1200, "incentive": 3000,
  "asset_new_value": 28000, "short_months": 12, "low_value": 30000
}
```

```bash
python -X utf8 engine.py --input lease.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例首季免租，第六季租金 24480.00 元，第九季租金 25704.00 元。仅触发 LOW_VALUE，严格模式返回 0。
演示另设申报负债 210000 元，故意触发 LIABILITY_CONFLICT，严格模式返回 2。

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 使任一 CRITICAL 返回 2，其他有效报告返回 0。参数或输入无效返回 1，错误写入标准错误。`-h` / `--help` 显示帮助。

## JSON 输入

单份租赁对象，拒绝多余、重复、缺失必填字段及 null。月和期从 1 起算，计数用 JSON 整数。
金额为元，范围 0 至 1000000000000000，最多两位小数。百分数默认 0 至 100，最多八位小数，5 表示 5%。
金额和百分数接受十进制数字或普通数字字符串（整数部分至多 16 位），不接受指数记法、布尔或非有限值。

|字段|条件和默认值|
|---|---|
|months|必填，1 至 600 月|
|frequency|必填，monthly 月付或 quarterly 季付，季付月数须为 3 的倍数|
|monthly_rent|必填，正月租，调整后月租亦受金额上限约束|
|annual_ibr_pct|必填，名义年增量借款利率百分数|
|free_ranges|默认空数组，各项 id、start、end 全必填，租期内闭区间，按月升序且无重叠|
|step|默认不递增，提供时必填 every_months（1 至 600 的整数）和 pct（递增百分数）|
|index_changes|默认空数组，各项 id、period、pct 全必填，付款期序号从 2 至末期严格递增，变动百分数大于 -100 且至多 100|
|deposit、direct_cost、incentive|各默认 0，起租日支付可退押金和初始直接成本，收取激励。激励不得超过初始负债加直接成本|
|asset_new_value|可选，正数，全新资产价值，缺省跳过低价值筛查|
|short_months、low_value|拟议 / PENDING_POLICY_PARAM，分别默认 12（1 至 600 的整数）和 30000 元|
|expected_liability|可选，申报初始负债，缺省跳过对账|

两类数组各至多 600 项。id 跨数组唯一，区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，仅用于校验。

## 核算规则与边界

- 月租每满 every_months 月从次月按上次月租递增并舍入，免租月仍计入间隔。乘累计指数因子后逐月舍入，免租月为零。季租汇总三个月。
- 名义年率百分数乘每期月数除以 1200 得期利率。初始负债为期末付款折现之和，含合同固定递增，起租指数因子为 1。初始使用权资产为初始负债加直接成本减激励。
- 指数变动视为当期期初已生效，累计因子连乘 (1 + pct / 100)，按原利率重估剩余付款。负债差额同步调整资产，减至零后超额计入收益，剩余期间重新直线折旧。
- Decimal 精度 64，ROUND_HALF_UP 到分。逆推未舍入现值，期初重估后负债减期末负债得本金，租金减本金得利息。免租期间本金可为负。折旧及直线租金按累计应摊额舍入后差分。
- 对照表按全期实际情景租金回算，排除押金、成本、激励，差额为直线租金减现金租金，累计正数表示费用领先付款。仅作比较，不与折旧及利息重复入账。
- 押金末期全额收回，仅列现金流。未模拟押金融资影响、预付、购买选择权、产权转移、税费、减值或浮动利率。筛查不自动采用豁免，须另核对合同与政策。

|检查|小于|等于|大于|
|---|---|---|---|
|months 对 short_months（拟议 / PENDING_POLICY_PARAM）|WARNING SHORT_TERM|同左|无|
|asset_new_value 对 low_value（拟议 / PENDING_POLICY_PARAM）|WARNING LOW_VALUE|同左|无|
|expected_liability 对初始负债|CRITICAL LIABILITY_CONFLICT|无|同左侧冲突|

利息为负、利息偏离未舍入现值乘期利率超过一分、负债或资产为负或勾稽失败、末期负债或资产或累计递延非零，触发 CRITICAL NON_CONVERGENCE。

## JSON 输出

金额均为两位小数字符串，百分数为普通十进制字符串，月数和期号为整数。

- title、disclaimer、policy 为标题、辅助核算声明和拟议政策标记。
- months、frequency、annual_ibr_pct、short_months、low_value、asset_new_value、expected_liability 为参数，后两项缺省为 null。
- deposit、direct_cost、incentive、initial_outflow（押金加成本减激励）、initial_liability、initial_rou、total_rent 为起租现金项目、初始计量和现金租金总额。
- alerts 数组各项含 level（WARNING 或 CRITICAL）、code（见边界）、message（中文提示）。
- schedule 数组每期含 period、index_pct（本期变动）、cash_rent、deposit_refund、net_outflow（租金减退款）、remeasurement（负债调整）、gain（重估收益）、interest、principal、closing_liability、depreciation、closing_rou、straight_rent、variance、deferred（累计差额）。

## 资源索引

- `engine.py` 提供命令行入口、内置演示和核算逻辑。
- `test_engine.py` 提供边界、对账及命令行回归测试。
