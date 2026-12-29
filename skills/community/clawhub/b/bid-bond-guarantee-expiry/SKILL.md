---
name: bid-bond-guarantee-expiry
display_name: "招投标投标保证金、履约保函与质保保函有效期、退还超期罚息与索赔截止日追踪器"
version: "1.0.0"
description: "Audit deposit refunds, guarantee coverage, claims, facility exposure and commissions."
description_zh: "按基准日复核保证金退还、保函期限、索赔窗口、授信及手续费。"
---
# 招投标投标保证金、履约保函与质保保函有效期、退还超期罚息与索赔截止日追踪器

供承包方跟进回款与续保、采购方核查退还与索赔。仅作辅助工具，非最终审计或法律意见。
全部期限、日历、费率、额度及计费口径均为 **拟议 / PENDING_POLICY_PARAM**，须依适用文件确认。
不推定法定期限、法定罚息或实际索赔权，不联网获取利率和假期。

## 使用示例

在技能目录运行 Python 3.10+，仅需标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input portfolio.json --format json --strict-exit
python -X utf8 engine.py --input portfolio.json --format md --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input PATH`（用 `-` 从标准输入读取 UTF-8 JSON）。
`--format json|md` 默认 json。正常返回 0，启用 `--strict-exit` 且有 CRITICAL 返回 2，
仅 WARNING 仍返回 0。参数、文件或数据无效返回 1，错误写入 stderr。

portfolio.json 示例

```json
{
  "as_of": "2026-06-01",
  "facility_limit": "200000",
  "refund_workdays": 5,
  "window_days": 30,
  "holidays": [],
  "workdays": [],
  "deposits": [
    {"id":"D-1","kind":"bid","amount":"36500","trigger_date":"2026-05-18","annual_pct":"1.5"}
  ],
  "guarantees": [
    {"id":"G-1","kind":"performance","amount":"100000","issued_on":"2026-03-01",
     "expiry":"2026-07-01","milestone":"2026-07-01","claim_deadline":"2026-07-01",
     "period_days":90,"period_pct":"0.2","billed_fee":"400.00"}
  ]
}
```

应退日 2026-05-25，逾期 7 天，利息 10.50 元。保函剩 30 天，计 2 期共 400.00 元，
授信使用率 50.00%。两项临期提醒和一项逾期未退，严格模式返回 2。

## 输入约定

只接受列出的字段，拒绝重复键。键名和字符串值均禁止 C0、DEL 和 C1 控制字符
（U+0000 至 U+001F、U+007F 至 U+009F）。输入日期和计算出的应退日都必须是
有效的 `YYYY-MM-DD` 日期，范围为 0001-01-01 至 9999-12-31。应退日越界时返回 1。

数值用普通十进制 JSON 数字或字符串，最长 64 字符（含符号和小数点）。
字符串须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，JSON 数字还须符合 JSON 语法。
两种形式均拒绝科学计数法、非有限值和数值内部的空白。布尔值无效。
输入金额（facility_limit、amount、billed_fee）单位为元，非负，精确到分。
整数部最多 20 位，字符串的前导零计入位数，负号不计入。仅允许非负值的字段可写负零，正值字段不接受零。
百分数 0 至 100，最多 8 位有效小数，1 表示 1%。天数为 0 至 3660 的整数。
精度校验忽略小数末尾的零。

|位置|必填|可选及含义|
|---|---|---|
|根对象|as_of 基准日、facility_limit 授信限额、deposits 现金数组、guarantees 保函数组，合计至少一笔|refund_workdays 默认 5、window_days 默认 30、holidays 休息日和 workdays 补班日均默认空日期数组，不可重复或交叉|
|每笔共有|id 全组合唯一，1 至 64 位英文字母、数字、下划线或短横线，区分大小写。kind 为 bid 投标、performance 履约、advance 预付款、warranty 质保。amount 正金额|无|
|现金|trigger_date 退还起算事件日、annual_pct 存款年利率|returned_on 实退日，省略表示未退。起算日 ≤ 实退日或基准日 ≤ 基准日|
|保函|issued_on 开立日、expiry 到期日、milestone 应覆盖至的节点日、claim_deadline 独立索赔截止日、period_days 正周期天数、period_pct 每期费率|released_on 实际解保日，缺省未解保。billed_fee 全期账单金额，缺省跳过比对|

开立日不得晚于基准日、到期日、节点日、索赔截止日或解保日。解保日不得晚于基准日。
中标与未中标分别录入经确认的起算事件（如签约或通知）。节点按业务填写投标保障终点、
验收日、预付款抵扣完成日或缺陷责任期结束日。索赔截止可独立于到期日。

## 规则与边界

|检查|计算与触发|
|---|---|
|退还|起算次日开始计周一至周五，扣休息日、加补班日。0 天即起算日。实退日或基准日 ≤ 应退日无警报，超过时未退 CRITICAL REFUND_OVERDUE，已退 WARNING LATE_RETURN|
|利息|逾期自然日从应退次日至实退日或基准日，最低 0。本金 × 年利率百分数 × 逾期天数 ÷ 36500，单利|
|覆盖|到期日与实际解保日取早，早于节点 CRITICAL COVERAGE_GAP，相等或更晚通过。已解保仍查历史缺口|
|提醒|仅未解保。到期、索赔分别减基准日，负数 CRITICAL EXPIRY_PASSED 或 CLAIM_PASSED，0 至 window_days 含两端 WARNING EXPIRY_NEAR 或 CLAIM_NEAR，更远无提醒|
|授信|未解保面额全额占用，过期亦保留。大于限额 CRITICAL FACILITY_EXCEEDED，等于或低于通过。零额度使用率为 null|
|银行费|开立至保障结束首尾均计，按完整期限预估，不足一期按一期。面额 × 每期费率百分数 × 期数 ÷ 100，与账单不等 CRITICAL FEE_CONFLICT|

单一币种和授信池，假设整笔退还或解保、固定费率，不处理部分释放、复利、阶梯费和自动展期。
所有金额及使用率按 ROUND_HALF_UP 保留两位，逐笔舍入后合计，比较额度使用原金额。

## JSON 输出

- 根对象含 title、policy、disclaimer、as_of、refund_workdays、window_days、holidays、workdays（日期升序）、
  facility_limit、credit_used 已用、available 剩余额度（可负）、utilization_pct 使用率、
  cash_tied 未退本金、total_interest 含历史逾期利息、total_fee 全部保函费、deposits、guarantees、alerts。
- deposits 含每笔全部输入字段，另加 due_date 应退日、overdue_days 逾期天数、interest 利息。
- guarantees 含每笔全部输入字段，另加 expiry_days 到期剩余天数、claim_days 索赔剩余天数、periods 期数、fee 重算手续费。
- 可选明细字段缺省输出 null。天数和期数为 JSON 整数，金额、百分数为十进制字符串（零额度使用率除外）。
- alerts 每项含 level（WARNING 或 CRITICAL）、id（组合级为 null）、code（见边界表）、message 中文提示。无警报为空数组。

## Markdown 输出

报告包含组合汇总、风险提示、保证金退还表和保函与索赔表。风险提示及两张表中的记录编号
均使用行内代码，保留原始大小写和下划线，例如 `K`、`_K_`、`_G_`。组合级预警显示“组合”。
JSON 中的记录编号保持原值。

## 资源索引

- `engine.py` 商务台账计算与中文 Markdown 报告
- `test_engine.py` 边界、异常输入、文档示例和 CLI 回归测试
- `SKILL.md` 输入输出契约及适用范围
