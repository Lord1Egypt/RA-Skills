---
name: saas-sla-uptime-credit-calc
display_name: "商业 SaaS / 云服务月度可用率、豁免窗口扣除与阶梯赔付抵扣核算器"
version: "1.0.0"
description: "Audit per-SKU outage unions, documented exclusions, credit tiers, filing dates and repeated SLA breaches."
description_zh: "核对商业多租户 SaaS 或 API 的月度可用率、赔付抵扣及持续违约解约条件。"
---
# 商业 SaaS 月度 SLA 核算

仅为辅助核算工具，不构成最终审计、赔付或解约认定。所有默认和自定义合同参数均为**拟议 / PENDING_POLICY_PARAM**。
适用于单个租户同一申报日的多 SKU 账单。仅核算同币种月费对应的服务抵扣或等额退款，两者不可重复领取。

## 使用示例

在技能目录使用 Python 3.10+，将下方 JSON 保存为 case.json。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

--demo 和 --input 路径必选其一。--format 取 json（默认）或 md。
输入或参数错误返回 1，诊断写入标准错误。有效输入默认返回 0，加 --strict-exit 时有 CRITICAL 返回 2，否则返回 0。

```json
{
  "month": "2026-04",
  "claim_date": "2026-05-30",
  "policy": {
    "tiers": [
      {"below_pct": "99.9", "credit_pct": 10},
      {"below_pct": 99, "credit_pct": 25},
      {"below_pct": 95, "credit_pct": 50}
    ],
    "cap_pct": 30,
    "claim_days": 30,
    "notice_hours": 24,
    "consecutive_months": 3,
    "rolling_breaches": 4
  },
  "skus": [{
    "id": "API",
    "monthly_fee": "1000.00",
    "prior_breaches": [false,false,false,false,false,false,false,false,false,false,false],
    "incidents": [
      {"id":"I1","start":"2026-04-02T00:00:00Z","end":"2026-04-02T02:00:00Z"},
      {"id":"I2","start":"2026-04-02T01:00:00Z","end":"2026-04-02T02:00:00Z"}
    ],
    "exclusions": [{
      "id":"E1","kind":"maintenance","evidence":"LogA",
      "start":"2026-04-02T00:00:00Z","end":"2026-04-02T01:00:00Z",
      "notice_at":"2026-04-01T00:00:00Z"
    }]
  }]
}
```

示例合并停机 7200 秒，豁免 3600 秒，净停机 60 分钟，可用率 99.861111111%，可申报 100.00 元，严格模式返回 2。

## 输入约束

UTF-8 JSON 对象，拒绝重复键、多余字段和缺失必填项。数值接受普通十进制数或同格式字符串，整数部分 1–16 位，禁止指数、布尔和非有限数，负零归零。
标识以英文字母开头，后接英文字母、数字、下划线或短横线，总长 1–40，区分大小写。

- month 为 UTC 账月 YYYY-MM，claim_date 为次月首日或以后的申报日 YYYY-MM-DD。日期及截止日须在公历 0001–9999 年内。
- skus 为 1–1000 项数组。每项必填唯一 id、monthly_fee（0 至 10 的 15 次方元，最多两位小数）、prior_breaches、incidents、exclusions。
- prior_breaches 按从旧到新排列，必须恰有前 11 个自然月的布尔值，true 为违约。历史不足时不能推定达标。
- incidents 和 exclusions 各为 0–10000 项，必填 id、start、end。窗口 id 在所有 SKU 和两类窗口中全局唯一。时间为 YYYY-MM-DDTHH:MM:SSZ，月初 ≤ start < end ≤ 次月初，跨月先拆分。数组可乱序。
- exclusions 另需 kind，取 maintenance（计划维护）、customer（客户原因）、force_majeure（不可抗力）。可填 evidence 凭证标识，仅维护可填 notice_at 通知时间，格式同 start，可早于账月。晚于开始时间为输入错误。
- policy 可省略，内部各字段可单独覆盖，默认值见示例。tiers 整组替换，1–100 项，必填严格递减的 below_pct 和严格递增的 credit_pct，均大于 0 且不超过 100。cap_pct 为 0–100。百分数最多六位小数。
- claim_days 为 0–3650 整数日（0 表示截止于月末当天，所有月后申报均逾期），notice_hours 为 0–8760 整数小时。consecutive_months 和 rolling_breaches 各为 1–12 整数月。

## 判定与边界

|项目|规则|
|---|---|
|停机|每 SKU 分别合并左闭右开、重叠或相接的故障和合格豁免。仅扣两组并集的交集|
|豁免|缺凭证给 WARNING NO_EVIDENCE。凭证齐全的维护须提前通知且提前量 ≥ notice_hours，否则 WARNING NOTICE_REJECTED。两类警告均拒绝相应窗口|
|可用率|（整月秒数 − 净停机秒数）× 100 / 整月秒数。用交叉乘法严格小于阈值才命中，取最高抵扣率，命中即 CRITICAL SLA_BREACH|
|默认阶梯|≥99.9% 无抵扣，≥99% 且 <99.9% 抵扣 10%，≥95% 且 <99% 抵扣 25%，<95% 抵扣 50%|
|封顶|逐 SKU 用月费乘较小比例。抵扣率超过 cap_pct 时 WARNING CAP_APPLIED。金额按 ROUND_HALF_UP 到分后汇总|
|时限|月末日期加 claim_days 个自然日，含截止日。逾期仍保留封顶额，申报额归零，违约 SKU 触发 CRITICAL CLAIM_LATE|
|持续违约|含当月的 12 个月内，截至当月连续违约或累计违约达到对应门槛即 CRITICAL CHRONIC，逾期不消除违约记录|

## JSON 输出

所有数值输出为非指数十进制字符串。金额固定两位，分钟小数和可用率展示使用 ROUND_HALF_UP。

- 顶层 policy 为拟议标签，parameters 为补全的输入 policy，disclaimer 为辅助工具声明。month、claim_date 同输入，total_seconds、total_minutes 为全月长度，deadline 为截止日期，timely 为按期布尔值，total_claimable 为可申报合计。
- skus 数组保留 id、monthly_fee，accepted_exclusions 为合格窗口 id 数组（可与故障无交集）。gross_seconds、excluded_seconds、net_seconds 分别为合并停机、实际扣除及净停机秒数。net_minutes 保留六位，uptime_pct 保留九位。
- 每项另含 breach（违约布尔值）、credit_pct（封顶前比例）、gross_credit（原额）、capped_credit（封顶额）、claimable（可申报额）、consecutive（连续月数）、rolling_12（累计月数）、termination_eligible（解约复核布尔值）。
- alerts 数组各项为 sku、level、code、message，均为字符串，无风险时为空数组。

不验证凭证真实性、历史记录或合同效力，不自动申报。未覆盖部分月计费、跨 SKU 共用额度和工作日顺延。

## 资源索引

- engine.py 提供离线计算及中文报告。
- test_engine.py 提供边界、命令行及文档示例回归测试。
