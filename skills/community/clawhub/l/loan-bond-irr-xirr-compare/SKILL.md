---
name: loan-bond-irr-xirr-compare
display_name: "贷款/债券/设备融资租赁 IRR/XIRR/NPV 与等额本金/等额本息/气球贷精确比选器"
version: "1.0.0"
description: "Compare borrower cash flows, amortization, effective rates and prepayment costs offline."
description_zh: "比选贷款、债券、专项债和设备租赁，核对还本、费用、保证金、实际成本与提前结清。"
---
# 融资成本比选

适用于同一起始日、同一本金的报价比选，或按不规则日期复核单笔融资。
仅作融资测算辅助工具，不构成最终审计、法律或投资意见。上限均为拟议 / PENDING_POLICY_PARAM，
由使用者提供，不预设法定利率。

## 使用示例

在本目录执行，Python 3.10+，仅用标准库。将下方 JSON 保存为 UTF-8 的 quotes.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input quotes.json --format json --strict-exit
```

```json
{
  "loan_amount": "10000.00",
  "start_date": "2026-01-01",
  "discount_pct": 5,
  "cap_pct": 10,
  "prepay_period": 1,
  "quotes": [
    {"id":"A","mode":"annuity","frequency":2,"periods":2,
     "annual_rate_pct":5,"upfront_fee":20,"penalty_pct":1},
    {"id":"B","mode":"custom","frequency":2,"deposit":500,
     "payments":[
       {"date":"2026-05-01","principal":4000,"interest":200},
       {"date":"2027-01-01","principal":6000,"interest":250,"handling_fee":10,"balloon":1000}
     ]}
  ]
}
```

必选且互斥的来源为 `--demo` 和 `--input <path.json>`。可选 `--format json|md` 默认 md，
`--strict-exit` 启用红线退出码。用 `-h` 或 `--help` 查看帮助。
正常或仅 WARNING 返回 0，CRITICAL 在严格模式返回 2（演示含此情形），否则返回 0。
输入错误一律返回 1，错误写入标准错误流。

## JSON 输入

拒绝重复键、多余字段、布尔数字和非有限数。金额单位元，范围 0 至 10 的 15 次方，最多两位小数。
所有 *_pct 均为百分数，5 表示 5%，范围 0 至 1000，最多八位小数。
金额、百分数接受 JSON 数字或普通十进制字符串。期数和频次须为 JSON 整数。日期格式 YYYY-MM-DD。

|层级|必填|可选和约束|
|---|---|---|
|根|loan_amount 正本金、start_date 放款日、discount_pct 年有效折现率、cap_pct 拟议年化上限、quotes 报价数组 1 至 50 项|prepay_period 指定已付期数，默认 0 即放款后，0 至 599，须早于所有末期且尚有本金|
|报价通用|id 唯一且区分大小写，首位英文字母，其后可用英文字母、数字、下划线、短横线，共 1 至 32 位。mode、frequency 每年期数取 1、2、3、4、6、12|upfront_fee 前置费、deposit 保证金、penalty_pct 剩余本金罚金率，均默认 0|
|annuity 等额本息、equal_principal 等额本金、bullet 先息后本|periods 期数 1 至 600、annual_rate_pct 名义年率|basis 默认 declining 按余额，flat 按初始本金。handling_fee 每期手续费默认 0。前两类可给 balloon 末期保留本金，默认 0，最多为本金。bullet 自动全额尾款|
|custom 自定义|payments 逐期数组 1 至 600 行|按行指定本息，不接受自动计息参数|
|payments 每行|date 严格递增且晚于起始日，跨度不超过 220000 天；principal 本金、interest 利息|handling_fee 手续费、仅末行可给 balloon 其中尾款，均默认 0|

## 确定性规则与边界

- Decimal 计算，内部精度 80 位，金额按 ROUND_HALF_UP 到分。自动日期按起始日锚定每 12/frequency 个月，短月取月末。
- 每期利率 r 为名义年率除以 frequency，利息逐期取分。本金 P、尾款 B、期数 n。
  等额本息常规每期付款为 (P−B)r / (1−(1+r)^(-n)) + Br，取分后减当期利息。
  等额本金、零息或平息每期还本 (P−B)/n 取分。非末期还本限制在 0 至余额减 B，末期清偿全部余额。
- 放款时扣前置费和保证金，末期原额无息退保证金。净支出为所有本息、前置费和手续费之和，毛支出再加保证金。
  融资方 NPV 为净到账加各期净流量按 (1+年折现率)^(实际天数/365) 折现后的合计。
- 二分求 NPV 为零的非负根，先倍增上界（超过 10 的 30 次方报错），最多再迭代 170 次。
  期 IRR 按行等距，APR = IRR × frequency，EAR = (1+IRR)^frequency − 1。
  XIRR 按 ACT/365，日期不规则时优先看 XIRR。末期净流入且总成本为正时仅取唯一非负根。
- 假设指定期付款后即结清，保证金立即退回，未到期利息和手续费全免。
  保本罚金 = 剩余净支出折现至结清日 − 当时本金余额 + 保证金，取分。
  节省 = 保本罚金 − 实际罚金。不同频次的同一期号可能对应不同日期。

|条件|处理|
|---|---|
|净到账 ≤ 0、还本合计不等于本金、尾款超过当期本金、日期越界|无效，返回 1|
|平息 / 末期净流入|WARNING FLAT / REFUND。零成本且末期净流入可能多解，返回 1|
|XIRR 低于 / 等于 / 高于 cap_pct|前两者不触发，超过触发 CRITICAL XIRR_CAP。比较未展示舍入的比率，容差为 10 的负 40 次方|
|实际罚金低于 / 等于 / 高于保本罚金|节省为正 / 零 / 负，负保本罚金表示免费结清也不合算|

## JSON 输出

金额和百分数均为普通十进制字符串，分别保留 2 和 10 位小数。期号及频次为整数。

- 根对象含 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer、loan_amount、start_date、discount_pct、
  cap_pct、prepay_period、quotes、rankings、alerts。
- quotes 每项含 id、mode、frequency、proceeds 净到账、total_principal 还本合计、
  gross_outflow 毛支出、total_outflow 净支出、npv、irr_pct、apr_pct、ear_pct、xirr_pct、
  penalty 罚金、breakeven_penalty 保本罚金、prepay_saving 节省、schedule 明细。
- schedule 每行含 period（0 为放款）、date、principal、interest、upfront_fee、handling_fee、
  balloon（已含在 principal）、deposit 缴存、refund 返还、net 融资方净流量、balance 期末本金。
- rankings 值为报价编号数组，total_outflow、xirr_pct 从低至高，npv、breakeven_penalty、
  prepay_saving 从高至低。XIRR 按内部精度排序，同值按 id 升序。alerts 数组每项含 level、code、id、message。
- 不模拟税费、浮动利率重定价或违约处置。租赁残值按本金内尾款处理。自定义本息由输入方核实。

## 资源索引

- `engine.py` 离线命令行与计算逻辑
- `test_engine.py` 边界、对账、示例与命令行测试
- `SKILL.md` 参数和口径
