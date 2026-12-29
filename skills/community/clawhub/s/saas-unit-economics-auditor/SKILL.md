---
name: saas-unit-economics-auditor
display_name: "SaaS 与企业级商业模型财务复算器（ARR/NRR/LTV/CAC/回本周期/烧钱倍数/跑道）"
version: "1.0.0"
description: "Reconcile monthly ARR, retention, acquisition economics and cash runway offline."
description_zh: "复核 SaaS 财务模型、融资材料与董事会月报中的留存、获客和现金效率。"
---
# SaaS 与企业级商业模型财务复算器

仅供财务建模辅助复核，不构成注册会计师审计报告或最终审计结论。
适用于核对月报、投资人演示材料及预算情景。离线运行，Python 3.10+，仅标准库。

## 使用示例

在技能目录运行。将下方 JSON 保存为 model.json 可复现演示首月。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input model.json --format json --strict-exit
```

--demo 和 --input 文件路径必选其一。--format 支持 json（默认）和 md。
有效输入默认退出 0。--strict-exit 遇任意 CRITICAL 退出 2，只有 WARN 或无预警退出 0。
参数、文件或数据错误写入标准错误并退出 1。以上三条命令分别返回 2、0、0。

```json
{
  "months": [{
    "month": "2025-01",
    "begin_arr": 120000, "new_arr": 24000, "expansion_arr": 6000,
    "contraction_arr": 1200, "churned_arr": 4800, "end_arr": 144000,
    "opening_customers": 100, "new_customers": 20, "lost_customers": 4,
    "revenue": 12000, "cogs": 2400, "sm_spend": 10000, "arpa": 100,
    "cash_in": 12000, "cash_out": 16000, "cash": 60000,
    "prior_year_revenue": 8000, "fcf": -1200,
    "quarter_revenue": 33000, "prior_quarter_revenue": 30000,
    "prior_quarter_sm": 15000
  }]
}
```

本例 GRR 为 95%，NRR 为 100%，LTV/CAC 为 4，跑道为 15 个月，无预警。

## 输入约束

UTF-8 JSON，字段如上，全部必填，拒绝额外键与重复键。months 含 1 至 1200 个独立快照。
month 为唯一标识，1000-01 至 9999-12，严格升序，可跳月，不做跨月衔接校验。
数值用普通十进制数字或字符串，整数部分建议不超过 16 位，字符串限 1 至 16 位整数部分，
JSON 数字限 19 字符，最多两位小数，绝对值不超过 10 的 15 次方。仅 fcf 可负。
拒绝布尔值、非有限值和指数。金额均为元，ARR 为年化金额。

- begin_arr、new_arr、expansion_arr、contraction_arr、churned_arr、end_arr 依次为期初、新签、扩容、缩减、流失和申报期末 ARR。损失填正数或零。
- opening_customers、new_customers、lost_customers 为期初、新增和流失客户整数。流失限期初客户，缩减与流失合计不超过期初 ARR。
  期初、新签、流失 ARR 为正时对应客户数须为正。无留存客户时，期初 ARR 须全部流失，扩缩容为零。
- revenue、cogs、sm_spend、arpa 为当月收入、营业成本、销售营销支出、每账户月均收入。
- cash_in、cash_out 为月现金流入和流出（剔除融资），cash 为月末可用现金。
  prior_year_revenue 为上年同月收入，fcf 为本月自由现金流。
- quarter_revenue、prior_quarter_revenue、prior_quarter_sm 为最近完整季度收入、前一季度收入及前一季度销售营销支出。季度口径由录入方核对。

## 输出和规则

JSON 根对象含 title、disclaimer、policy 三个字符串及 months 数组。
每项含 month、metrics 对象及 alerts 数组。每条预警含 level、code、message 三个字符串。
metrics 包含下表所有字段。数值为定点字符串，百分数按百分点表示，ROUND_HALF_UP 保留最多六位小数，
去末尾小数零，负零归零。分母为零或不适用输出 null，Markdown 显示 —。预警按舍入前数值判断。

|metrics 字段|计算口径|
|---|---|
|expected_arr|期初 + 新签 + 扩容 − 缩减 − 流失|
|end_arr、arr_gap、net_new_arr|申报期末、申报减复算、复算减期初|
|grr_pct、nrr_pct|期初扣除缩减和流失后除以期初（最高 100%），NRR 分子另加扩容|
|logo_churn_pct、dollar_churn_pct|流失客户 / 期初客户、流失 ARR / 期初 ARR（不含缩减）|
|gross_margin_pct、cac|（收入 − 成本）/ 收入、销售营销支出 / 新增客户|
|ltv、ltv_cac|月 ARPA × 毛利率 / 月客户流失率、LTV / CAC。零流失时两者均为空|
|payback_months|CAC /（月 ARPA × 毛利率），月户均毛利非正时为空|
|magic_number|季度收入环比差额 × 4 / 前季销售营销支出|
|net_burn、burn_multiple|流出减流入、净烧钱额 / 净新增 ARR。净新增非正时倍数为空|
|growth_pct、fcf_margin_pct、rule_of_40_pct|月收入同比增速、FCF / 收入、两率相加（仅展示）|
|runway_months|现金 / 月净烧钱额，净烧钱额非正时为空|

### 预警边界

所有基准阈值均为拟议 / PENDING_POLICY_PARAM。空指标不触发阈值预警。

|条件|level 与 code|
|---|---|
|arr_gap 非零（正负均触发）|CRITICAL ARR_GAP|
|跑道 < 6 个月|CRITICAL RUNWAY_CRITICAL|
|6 ≤ 跑道 < 12 个月|WARN RUNWAY_WARN|
|LTV/CAC < 3|WARN LOW_LTV_CAC|
|跑道 ≥ 12 或 LTV/CAC ≥ 3|对应指标无预警|

LTV 假设流失与月户均毛利恒定，跑道假设烧钱速度不变。工具不验证原始凭证、客户分群或未来现金流。

## 资源索引

- engine.py 提供命令行、计算与中文报告。
- test_engine.py 提供边界、输入、示例和退出码测试。
