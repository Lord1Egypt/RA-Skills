---
name: saas-billing-proration-mrr
display_name: "SaaS 订阅计费按日折算（Proration）、升降配账单、递延收入摊销与 MRR 留存复算器"
version: "1.0.0"
description: "Audit subscription changes, prepaid revenue schedules and monthly MRR cohorts offline."
description_zh: "按天或秒核对订阅变更净额，逐票分摊预付收入，复算月度 MRR 和同期群留存。"
---
# SaaS 订阅账单复核

适用于升降配、增减席位、折扣变化、年转月、预付台账对账及 MRR 月结。
仅为辅助复算工具，不构成最终审计意见或收入确认结论。可辅助 ASC 606 / CAS 14
场景下已确定金额与服务期的复核，履约义务、合同修改、对价分配及适用性须另行判断。
不推断税费、汇率、实际回款或宏观单位经济指标。输入仅用脱敏标识。

## 使用示例

在本目录用 Python 3.10+ 执行。将下方 JSON 保存为 input.json。

~~~bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
~~~

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
输入或参数错误返回 1，错误写入 stderr。有效报告通常返回 0，指定 `--strict-exit` 且存在
CRITICAL 时返回 2。演示含超差账单，严格模式返回 2。

~~~json
{
  "convention": "daily",
  "changes": [{
    "id": "A1", "unit": "day", "at": "2024-04-16", "billed": "50.00",
    "old": {"start": "2024-04-01", "end": "2024-05-01", "price": 100, "seats": 1},
    "new": {"start": "2024-04-01", "end": "2024-05-01", "price": 100, "seats": 2, "discount_pct": 0}
  }],
  "invoices": [{
    "id": "I1", "billed_on": "2024-01-01", "start": "2024-01-01", "end": "2024-04-01", "amount": 91
  }],
  "reported_closing": {"2024-01": 60},
  "events": [
    {"id": "E1", "subscription": "S1", "at": "2024-01-01T00:00:00Z", "mrr": 100},
    {"id": "E2", "subscription": "S1", "at": "2024-04-16T00:00:00Z", "mrr": 200}
  ]
}
~~~

预期抵扣 50.00 元，新增 100.00 元，净额 50.00 元。前三月分别确认 31、29、31 元，
首购群四月末留存 200.00%，alerts 为空，退出 0。

## 输入约定

UTF-8 JSON 对象，拒绝未知字段、重复键和重复记录 id。三个独立台账 changes、invoices、
events 均为可选数组，合计至少一条。变更净额不会自动生成预付发票或 MRR 事件。
另可传 convention 和 reported_closing。以下记录字段除标明默认值外均必填。

- id 和 subscription 匹配 `[A-Za-z][A-Za-z0-9_-]{0,47}`，id 跨表唯一。
- 数值接受普通十进制数或字符串，整数部分最多 22 位，禁布尔值、指数和非有限数。
  金额统一为元，最多两位小数，默认范围 0 至 10^15。日期用 YYYY-MM-DD，
  秒级时间用 UTC YYYY-MM-DDTHH:MM:SSZ，区间左闭右开。
- changes 每条含 id、unit（day 用日期，second 用秒级时间）、at（变更时点）、
  billed（实际净账单，可负，绝对值至多 10^21）、old 和 new。两方案各含 start、end、
  price（完整周期单席价）、seats（0 至 1000000 整数）及可选 discount_pct
  （减免百分数，默认 0，范围 0 至 100，最多六位小数）。两周期均须覆盖 at；
  年转月可将新周期设为从 at 开始的完整月。
- invoices 每条含 id、billed_on、start、end（三者用日期，开票日不晚于起始日，
  end 晚于 start）、amount（正数）。convention 默认 daily，也可选 equal_monthly。
  reported_closing 可选，格式为摊销范围内 YYYY-MM 到账载期末余额的对象。
- events 每条含 id、subscription、at（秒级）、mrr（变更后已归一到月的经常性金额）。
  需从首次付费提供完整历史，全表按时间非降序，同订阅严格递增。拒绝零变动。
  逐票月份合计及同期群矩阵各限 200000 行。

## 复算规则与边界

业务口径与阈值均为拟议 / PENDING_POLICY_PARAM。Decimal 按 ROUND_HALF_UP 舍入到分。

|情形|处理|
|---|---|
|start ≤ at < end|每侧单独计算单价 × 席位 × (1 − 减免率) × 剩余天或秒 / 周期总天或秒，分别舍入|
|实计减应计的绝对值 < 或 = 0.01 元|通过，应计为新收费减旧抵扣|
|绝对值 > 0.01 元|CRITICAL，INVOICE_VARIANCE|
|daily / equal_monthly|按实际服务日数 / 触及的自然月数等分（不足月也算一个月），按累计份额舍入后取相邻差|
|账载期末与复算不等|CRITICAL，CLOSING_CONFLICT；未提供的月份只计算余额|
|首次正额 / 从零恢复|New / Reactivation|
|正额上升 / 下降仍正 / 降至零|Expansion / Contraction / Churn|

从最早开票月的期初零余额开始，逐月按期初 + 开票 − 确认 = 期末滚动至最后服务月。
MRR 从首事件月补齐至末事件月。每个首购月的分母为群内各订阅首次正额之和，
分子为该群观察月末 MRR（含恢复与扩张），比率乘 100 保留两位，可超过 100%。

## JSON 输出

金额、百分数及折算计数均为定点字符串。顶层含 policy、disclaimer、tolerance、
convention 和以下数组，无对应业务时数组为空。

|数组|逐行字段|
|---|---|
|changes|id、unit、at、credit、charge（两者各含 remaining、total、amount）、expected、billed、variance（实计减应计）|
|schedules|id、recognized（YYYY-MM 到确认额）|
|deferred|month、opening、billings、recognized、closing、reported_closing（缺失为 null）|
|events|id、subscription、at、kind、before、after、delta（带符号）|
|mrr|month、opening、New、Expansion、Contraction、Reactivation、Churn、closing，变动均为正向幅度，收缩和流失作减项|
|cohorts|cohort、month、initial、ending、retention_pct，按观察月展开的矩阵|
|alerts|level（CRITICAL）、code、ref（变更 id 或核对月份）|

## 资源索引

- engine.py 提供离线命令行与内置演示。
- test_engine.py 提供 unittest 回归测试，含文档示例。
