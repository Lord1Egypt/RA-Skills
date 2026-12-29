---
name: partner-rebate-mdf-dealreg
display_name: "渠道代理商/分销商阶梯返利、市场发展基金（MDF）核销与报备撞单（Deal-Reg）冲突审计器"
version: "1.0.0"
description: "Audit quarterly or annual net partner rebates, MDF reimbursements and active deal registration conflicts."
description_zh: "按认证人数和退货后净额复算渠道返利，检查市场基金凭证、出资上限、余额与报备优先权。"
---
# 渠道伙伴激励与报备审计

适用于季度或年度结算、市场活动核销及渠道争议复核。每次输入一个周期的伙伴汇总和一份报备快照。
所有档位、费率、门槛、期限、上限及裁决规则均为 **拟议 / PENDING_POLICY_PARAM**。
本工具仅辅助核算与复核，不构成最终审计结论或付款、报备授权。

## 使用示例

在技能目录用 Python 3.10+ 运行。将下方 JSON 保存为 input.json。

~~~bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
~~~

--demo 和 --input 路径必选其一。--format 可选 json 或 md（默认 md），-h 或 --help 显示帮助。
正常完成返回 0。--strict-exit 下存在 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。无效输入返回 1，错误写入 stderr。

~~~json
{
  "period":"2025-Q1", "as_of":"2025-04-02T00:00:00Z",
  "deadline":"2025-04-10T00:00:00Z", "mdf_pct":2, "match_pct":50,
  "tiers":{
    "Silver":{"floor":0,"rate_pct":1,"min_cert":1},
    "Gold":{"floor":100000,"rate_pct":2,"min_cert":2},
    "Platinum":{"floor":300000,"rate_pct":4,"min_cert":4}
  },
  "partners":[{
    "id":"P1","bookings":160000,"returns":10000,"certified":2,
    "method":"marginal","claimed":2000,
    "claims":[{"id":"M1","submitted_at":"2025-03-30T00:00:00Z",
               "cost":4000,"amount":2000,"proof":true}]
  }],
  "registrations":[
    {"id":"R1","partner":"P1","customer":"C1","products":["A","B"],
     "submitted_at":"2025-03-01T00:00:00Z","verified":true,
     "expires_at":"2025-04-01T00:00:00Z","extended_until":"2025-04-30T00:00:00Z"}
  ]
}
~~~

示例无告警，退出 0。净额 150000.00，Gold 追溯 3000.00，分段核算 2000.00，基金剩余可用 1000.00，R1 有效。

## JSON 输入

UTF-8（可带 BOM）。上例列出全部字段，只有 extended_until 可省略。拒绝重复键、未知字段和空数据集。
各数组最多 10000 项，partners 和 registrations 可单独为空。ID 区分大小写，1 至 64 位，
首字符为 ASCII 字母、数字或基本汉字（U+4E00 至 U+9FFF），后续还允许下划线、点、短横线。
伙伴、核销、报备 ID 分类别全局唯一。所有时间均为 YYYY-MM-DDTHH:MM:SSZ，UTC 整秒。
数值接受普通十进制 JSON 数字或字符串，非负，整数部分最多 24 位，拒绝指数、布尔与非有限值。
金额单位元，最多两位小数。人数为整数值，人数及百分数最多六位小数。百分数范围 0 至 100，2 表示 2%。

- period 为 YYYY 或 YYYY-Q1 至 YYYY-Q4（年份 1000 至 9999）。as_of 审计时点和 deadline 核销截止不得早于周期起点。
- tiers 固定含 Silver、Gold、Platinum。floor 为净额起点，严格递增。rate_pct 返利率和 min_cert 最低认证人数分别不递减。
- partners 每项含 id、bookings 订货额、returns 退货额（不得超过订货）、certified 认证人数、method（retroactive 或 marginal）、claimed 申报返利和 claims 数组。
- mdf_pct 为计提率，match_pct 为可报销成本比例。claims 每项含 id、submitted_at（周期开始至审计时点）、cost 活动成本、amount 核销申请额（两者均为正）、proof 执行凭证是否具备（布尔）。
- registrations 每项含 id、partner 伙伴 ID（独立名册，可不在本期结算）、customer 客户 ID、products 非空不重复产品 ID 数组、submitted_at（不晚于审计时点）、verified（提交时间是否已核验，布尔）、expires_at（晚于提交）及可选 extended_until（已批准的新期限，须晚于原期限）。

## 规则与边界

Decimal 运算，按 ROUND_HALF_UP 到分。两种返利各在合计后舍入一次，基金计提和每笔出资上限各自舍入。

|条件|处理|
|---|---|
|净额 = bookings − returns，达到起点且人数达标|取最高合格档。过金额门槛但人数不足时 WARNING CERT_SHORT，退到合格档，无合格档返利为零|
|retroactive / marginal|追溯按全部净额乘适用率。分段从各合格档起点算到下一合格档起点，最高合格档延至净额，首档以下无分段返利|
|申报减核算的绝对值 ≤ 0.01 / > 0.01|容许 / CRITICAL REBATE_VARIANCE|
|按净额 × mdf_pct / 100 计提|按提交时间、再按 ID 升序核销。缺凭证 NO_PROOF、晚于截止 MDF_EXPIRED、超过成本 × match_pct / 100 MATCH_EXCEEDED、超过当时余额 OVER_BUDGET 均 CRITICAL，可同时命中，整笔拒绝且不扣款|
|恰在截止 / 审计时点晚于截止|仍可核销 / 未用余额全部失效，保留截止前合格核销|
|报备至有效期限含当秒|过期不参评，延期已过 WARNING EXTENSION_EXPIRED。有效但未核验 WARNING UNVERIFIED|
|同客户同产品至少两条有效报备|逐产品 CRITICAL COLLISION，含同伙伴重复。最早已核验提交优先，无核验或最早并列则待复核|

## JSON 输出

金额、百分数和人数均为十进制字符串，金额固定两位，人数无小数。时间、标识符为字符串，状态为布尔。
- 根对象含 policy、disclaimer、period、as_of、mdf_pct、match_pct、deadline 及以下数组。
- tiers 按档位输出 name、floor、rate_pct、min_cert。
- partners 含 id、bookings、returns、certified、method、claimed、eligible_rev 净额、tier（未达标为 null）、retroactive、marginal、computed 所选返利、variance 有符号差额及 mdf 对象。
- mdf 含 accrued 计提、used 已用、forfeited 失效、available 可用及 claims 数组。各项为 id、submitted_at、cost、amount、proof、cap 出资上限、accepted 是否通过、balance 该笔处理后尚未清零的账余。
- registrations 含 id、partner、customer、products、submitted_at、verified、effective_until 最终期限、active 当前有效性。
- collisions 含 customer、product、ids 报备编号数组、winner 优先报备编号或 null。
- alerts 含 level、code、ref（伙伴或核销或报备编号，撞单为客户/产品）、message。

仅使用输入的周期汇总和凭证、认证、核验声明。基金按整期额度模拟，不核实时点流水或结转。
仅匹配审计时点有效的精确客户与产品 ID，不推断别名、产品层级或历史争议，不处理直销提成或报价折扣。

## 资源索引

- engine.py 提供离线 CLI、脱敏演示与中文报告。
- test_engine.py 提供 unittest 回归测试，可在本目录运行 python -X utf8 -m unittest discover -v。
