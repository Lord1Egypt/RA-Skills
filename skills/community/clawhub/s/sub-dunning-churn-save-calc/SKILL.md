---
name: sub-dunning-churn-save-calc
display_name: "订阅业务支付失败智能催收（Dunning）重试策略、挽回率与非自愿流失营收测算器"
version: "1.0.0"
description: "Audit same-card retries, recovered MRR, lifetime ROI and pre-expiry updater lift."
description_zh: "核查同卡重试风险，测算挽回漏斗、非自愿流失、到期前更新效果和催收净回报。"
---
# 订阅业务支付失败智能催收（Dunning）重试策略、挽回率与非自愿流失营收测算器

适用于已结束观察期的续费批次复盘、客服触达预算和宽限期评估。仅供辅助测算，不构成最终审计结论或卡组织处罚认定。

## 使用示例

从本目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

`--demo` 与 `--input` 二选一，路径为 UTF-8 JSON（可带 BOM），`-` 从标准输入读取。
`--format` 可选 json 或 md（默认）。`-h` / `--help` 显示帮助。
有效输入默认退出 0。加 `--strict-exit` 时有 CRITICAL 退出 2（演示包含此项），仅 WARNING 或无告警退出 0。
参数、读取、结构或记录矛盾等输入错误退出 1，错误写入标准错误流。

示例 sample.json（亦可直接传入标准输入）

```json
{
  "avg_lifetime_months": 6,
  "retry_fee": "0.25",
  "email_fee": "0.01",
  "sms_fee": "0.08",
  "grace_days": 7,
  "grace_cap_days": 7,
  "pre_dunning": {
    "baseline_count": 10, "baseline_saved": 2,
    "updater_count": 20, "updater_saved": 7
  },
  "failures": [
    {"id":"R1","mrr":"20.00","decline":"insufficient_funds","emails":2,"sms":1,
     "retries":[{"day":1,"result":"do_not_honor"},{"day":3,"result":"success"}]},
    {"id":"R2","mrr":"30.00","decline":"invalid_card","emails":0,"sms":0,"retries":[]}
  ]
}
```

示例退出 0。笔数挽回率 50.00%，MRR 挽回率 40.00%，流失 MRR 30.00 元，挽回 LTV 120.00 元，成本 0.60 元，净 ROI 19900.00%，到期前提升 15.00 个百分点。

## 输入约定

各层字段均必填，拒绝额外键、重复键。数字可为 JSON 数或数字字符串，普通十进制、整数部分 1–12 位 ASCII 数字，非负，无指数、空格、布尔值或非有限值。零允许最多 6 位小数，负零作零。以下整数在非零时不得含小数点。

|位置与字段|含义及约束|
|---|---|
|根 avg_lifetime_months|正数，预计剩余订阅月数，最多 2 位小数|
|根 retry_fee、email_fee、sms_fee|每次重试、每封邮件、每条短信单价，元，最多 6 位小数|
|根 grace_days、grace_cap_days|宽限天数及上限，整数，上限为拟议 / PENDING_POLICY_PARAM，无默认值|
|根 pre_dunning|独立到期前对照数据对象|
|pre_dunning.baseline_count、baseline_saved|基线组样本及挽回笔数，整数，挽回数不得超过样本量|
|pre_dunning.updater_count、updater_saved|到期前卡信息更新组样本及挽回笔数，同上|
|根 failures|1–100000 条初始失败，每笔续费一条|
|每笔 id、mrr|批内唯一脱敏编号（一个大写英文字母加 1–8 位 ASCII 数字），月经常性收入为正，元，最多 2 位小数|
|每笔 emails、sms|本次催收实际邮件与短信数量，整数|
|每笔 decline|初始拒付码，严格匹配下表|
|每笔 retries|0–1000 项，同一支付凭据的有序重试数组|
|每项 day、result|从初始失败日 0 起的正整数日，严格递增。结果为拒付码或 success，成功必须是末项|

## 规则与边界

|条件|处理|
|---|---|
|insufficient_funds、do_not_honor、processor_timeout|初始分类 SOFT|
|stolen_card、closed_card、invalid_card|初始分类 HARD|
|任一步首次出现硬拒付，之后同卡重试次数 = 0 / ≥ 1|无硬重试告警 / 每笔一次 CRITICAL HARD_RETRY，含后续所有尝试，即使中途转软或最终成功|
|grace_days < / = / > grace_cap_days|无 / 无 / WARNING GRACE_OVER_CAP，提示坏账与履约风险，拟议 / PENDING_POLICY_PARAM|
|任一比率分母为零|对应 JSON 值 null，Markdown 提示无法计算|

重试日独立于服务宽限期，可在停服后继续追收。重试步骤按序号汇总。成功全额挽回一次，未成功均按非自愿流失估算。
到期前两组应有可比观察口径，差值仅反映观察结果，不推断因果，不叠加到失败批次。
不执行扣款，不估算罚款，不模拟换卡后新凭据的扣款、账期折算或网关对账。拒付映射与风险判断需结合实际渠道复核。

## JSON 输出

顶层字段如下。数量、天数为整数，金额（元）、百分数及百分点为两位小数字符串，Decimal 全精度计算后各自 ROUND_HALF_UP 展示。百分数已乘 100。极小非零费用可能显示为 0.00，ROI 使用舍入前费用。

|字段|含义|
|---|---|
|policy、disclaimer|拟议 / PENDING_POLICY_PARAM 标记与辅助工具声明|
|grace_days、grace_cap_days|输入的宽限天数和上限|
|pre_dunning|对象，baseline_pct、updater_pct 分别为两组挽回数除以样本量，lift_pp 为更新组减基线组的百分点差|
|cases|逐笔数组，id、decline、classification（SOFT/HARD）、attempts（重试数）、hard_retries（硬拒后重试数）、recovered（成功布尔值）|
|steps|步骤数组，step 从 1 起，attempts、recovered、recovered_MRR 为本步尝试数、成功数与新增挽回额，recovery_pct 为本步成功数除以尝试数，cumulative_pct 为累计成功数除以全部初始失败数|
|failures、soft、hard|初始失败总笔数与软、硬拒付笔数|
|attempts、hard_retries、hard_retry_cost|重试总数、硬拒后重试数及后者对应费用（已含在重试费中）|
|recovered、recovery_pct|成功总笔数及其占全部初始失败的比例|
|failed_MRR、recovered_MRR、unrecovered_failed_MRR、mrr_recovery_pct|初始失败额、挽回额、两者之差、挽回额占失败额比例|
|saved_LTV|挽回 MRR × avg_lifetime_months，按收入估算，未折现|
|retry_cost、email_cost、sms_cost、total_cost|各实际数量乘单价及三项之和，不含初次扣款费|
|net_value、net_roi_pct|挽回 LTV 减总成本，及该净收益除以总成本|
|alerts|告警数组，每项含 level、code、message 三个字符串，空数组表示无告警|

## 资源索引

- `engine.py` 计算、输入校验、脱敏演示和双格式报告
- `test_engine.py` 单元与命令行测试
- `SKILL.md` 输入输出及边界说明
