---
name: bloodbank-fefo-wastage-audit
display_name: "医院血库/检验试剂先过期先出（FEFO）效期损耗率、冷库告警与跨院调剂预警审计器"
version: "1.0.0"
description: "Replay lot events and flag FEFO exceptions, wastage, shortages and unquarantined temperature excursions."
description_zh: "以批次台账回放出库，核查损耗、配血输注比、临期调剂、最低库存及越温隔离记录。"
---
# 血库与检验试剂库存复核

适用于库存盘点、冷库告警复盘和跨院调剂候选筛查。仅供院内运营辅助复核，不构成临床输血建议、调剂授权或最终审计结论。
所有默认和输入策略阈值均为 **拟议 / PENDING_POLICY_PARAM**，须由使用方核定。演示数据为虚构记录。

## 使用示例

在技能目录中运行，Python 3.10+，仅使用标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md`（默认 json）、`--strict-exit`，帮助用 `-h` 或 `--help`。
用 `--input -` 可从标准输入读取。成功返回 0，严格模式出现任一 CRITICAL 返回 2（演示即如此），仅 WARN 仍返回 0。输入或参数无效返回 1，错误写至 stderr。

以下为 input.json。预期无告警，可用 8，损耗率 0%，C/T 为 2，严格模式返回 0。

```json
{
  "as_of": "2026-04-05T00:00:00Z",
  "groups": [
    {"component":"RBC","group":"A+","par":8,"min_c":2,"max_c":6,"near_hours":72}
  ],
  "lots": [
    {"id":"L1","component":"RBC","group":"A+","received":"2026-04-01T00:00:00Z","expires":"2026-04-15T00:00:00Z","qty":10}
  ],
  "events": [
    {"id":"M1","type":"crossmatch","lot":"L1","at":"2026-04-02T00:00:00Z","qty":4},
    {"id":"I1","type":"issue","lot":"L1","at":"2026-04-02T01:00:00Z","qty":2},
    {"id":"T1","type":"transfuse","lot":"L1","at":"2026-04-02T02:00:00Z","qty":2,"issue_id":"I1"}
  ]
}
```

## 输入契约

UTF-8 JSON 对象，允许 BOM。下列字段全部必填，拒绝重复键、多余字段。键名与字符串值均不允许 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括 JSON 转义后解码出的控制字符。时间均为 UTC 的 YYYY-MM-DDTHH:MM:SSZ。
数值可用普通 JSON 数字或同形字符串，最多 30 位整数及 6 位小数，禁指数、前导零、布尔及非有限值。负零归零。
批号、事件号、组名由 1–64 个 ASCII 字母、数字、汉字（一至龥）、加号、减号或下划线组成，区分大小写。仅用脱敏标识。

- `as_of` 为盘点时刻。`groups` 为非空数组，`lots` 和 `events` 为可空数组。
- groups 每项有 `component, group, par, min_c, max_c, near_hours`。component 限 RBC、Platelets、FFP、Cryo、Reagent。component 与 group 联合唯一。
  group 为事先审核的血型兼容分组或试剂品规，同一组合内必须可互换。par 为非负整数，摄氏温区满足 −273.15 ≤ min_c < max_c。
  near_hours 为正数，RBC 固定 72，Platelets 固定 24，其余自行指定。
- lots 每项有 `id, component, group, received, expires, qty`。批号唯一，组须已配置，入库时间不晚于盘点且严格早于到期。qty 为入库原量。
- events 每项共有 `id, type, lot, at`。事件号唯一，lot 引用批号。全表 at 非递减，同秒依数组顺序处理，须在该批入库至盘点闭区间。
  所有 qty 为正整数。除输注外事件须有在库余量，单次操作量不得超过余量。

|type|额外字段|处理|
|---|---|---|
|issue|qty|扣减库存并检查 FEFO|
|discard|qty|扣减库存，已到期归入过期量，否则归入其他报废|
|crossmatch|qty|累计配血次数对应的单位量，可重复，不预留或扣减|
|transfuse|qty, issue_id|引用此前同批 issue，累计不得超过该笔出库量，不再扣库|
|temperature|c, quarantined|摄氏读数 ≥ −273.15，布尔值表示当次整批剩余库存是否已隔离，不支持解除隔离|

试剂禁配血与输注。配血与输注独立记录，不推算缺失配血。越温后即使恢复温区仍剔除该批余量。后续隔离保留历史告警。

## 判定边界（拟议 / PENDING_POLICY_PARAM）

|条件|结果|
|---|---|
|出库当时同组有已入库、未到期、有余量且未隔离未越温的更早到期批次|FEFO WARN，列出最早者，同效期不报|
|到期时刻起或已隔离、曾越温仍出库或配血|RESTRICTED CRITICAL，保留实际流水|
|输注时已到期|EXPIRED_TRANSFUSION CRITICAL|
|读数在闭区间外|未隔离 NO_QUARANTINE CRITICAL，已隔离 EXCURSION WARN|
|盘点剩余秒数 ≤ 0|EXPIRED CRITICAL，余量计入过期|
|未到期且已隔离或越温未隔离|QUARANTINED 或 EXPOSED，不计可用，不推荐调剂|
|其余余量距到期 ≤ near_hours|CRITICAL_EXPIRY CRITICAL，提示复核优先使用或调剂，超过窗口为 SAFE|
|可用量（含临期）< par|BELOW_PAR CRITICAL，等于不报|
|损耗率 ≤ 2%、(2%,5%]、> 5%|依次无告警、WASTAGE WARN、WASTAGE CRITICAL|
|C/T > 2|CT_HIGH CRITICAL，等于不报，有配血无输注为 CT_UNDEFINED WARN|

各组和总体分别按原始数量交叉相乘判定，可能同时告警。损耗量 = 过期在库余量 + 到期后报废 + 其他报废。
损耗率 = 损耗量 /（出库量 + 损耗量）× 100%，过期视同报废一次。C/T = 配血量 / 输注量。
汇总前应统一计量单位和统计期间，异质品规请分次运行。只覆盖输入流水，不推断临床相容性、预留、冷库采样缺口、运输 MKT 或检验质控。

## JSON 输出

数值为十进制字符串，去尾随小数零。比率 ROUND_HALF_UP 至最多四位小数，分母为零返回 null（Markdown 为 —）。

- 根对象含 `title, policy, disclaimer, as_of, totals, groups, stock, alerts`，前四项为标题、策略标签、声明与盘点时间。
- totals 含 `issued, expired, discarded, crossmatched, transfused, loss, denominator, wastage_pct, ct_ratio`，依次为出库、过期、其他报废、配血、输注、损耗、损耗率分母、百分数、C/T。
- groups 数组各项含输入组的六字段及 `available, below_par, totals`（可用量、是否低于最低库存的布尔值、同结构分组统计）。
- stock 数组仅列非零余量，含 `id, component, group, qty, expires, remaining_seconds, status`，qty 为在库余量，秒数可负，状态见边界表。
- alerts 数组含 `level, code, subject, message`，分别为 WARN 或 CRITICAL、规则码、对象（事件号、批号、成分/组名或 ALL）、中文提示。

## Markdown 输出

报告依次列出预警、分组与合计、在库明细。每条预警单独列出，同一规则在分组和总体（`ALL`）触发时分别保留。
预警对象、提示正文及两张表中的标识符按原文显示。Markdown 源码用反斜杠转义下划线及成对的加号、减号，例如 `\_L1\_` 渲染为 `_L1_`，与 `L1` 区分。JSON 保留原始标识符。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示和两种报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
