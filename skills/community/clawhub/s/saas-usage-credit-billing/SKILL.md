---
name: saas-usage-credit-billing
display_name: "SaaS 按量计费（Usage-Based）、预付额度包（Credit Pack）扣减、阶梯超额与账单对账器"
version: "1.0.0"
description: "Replay monthly SaaS credits, price overages, reconcile invoices and flag projected usage spikes."
description_zh: "复核单客户月度席位费、额度包扣减、超额阶梯、保底补差及账单差异。"
---
# SaaS 按量计费与账单对账

适用于客户侧调用量、AI 额度和固定席位混合账单。仅作账单复核辅助工具，不构成最终审计结论。
计价、结转及预警参数均为 **拟议 / PENDING_POLICY_PARAM**，使用前按合同核对。

## 使用示例

从本目录运行 Python 3.10+，仅需标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input invoice.json --format json
python -X utf8 engine.py --input - --format md --strict-exit
```

`--demo` 与 `--input` 二选一。文件为 UTF-8 JSON，支持 BOM，路径 `-` 读取标准输入。
`--format` 默认 json，可选 md。正常返回 0，输入或参数无效返回 1 并写入标准错误。
加 `--strict-exit` 后 CRITICAL 返回 2，单独 WARNING 仍返回 0。演示复算 205 元，两种告警均触发。

以下为 invoice.json 示例。先扣 P 的 50 和 BASE 的 100，剩余 1001 单位按两包收费 6 元。
席位费 40 元，最低消费补差 4 元，复算 50 元，差额 0.01 元，无告警。

```json
{
  "month": "2026-04", "cutoff": "2026-05-01T00:00:00Z",
  "seats": 2, "seat_price": "20.00", "included": 100, "rollover_pct": 20,
  "packs": [
    {"id":"P","kind":"promo","issued":"2026-04-01T00:00:00Z","expires":"2026-04-12T00:00:00Z","credits":50}
  ],
  "events": [{"id":"E","at":"2026-04-02T00:00:00Z","units":1151}],
  "pricing": {"mode":"block","block_size":1000,"block_price":"3"},
  "minimum":50, "commit_units":1000, "billed":"50.01"
}
```

## JSON 输入

除 rollover_pct 外示例顶层字段均必填。禁止额外字段和重复键。数值可用 JSON 数字或十进制字符串，
非负，整数部分最多 24 位，小数部分最多 12 位，拒绝指数、布尔和非有限值。整数允许零小数尾数。
所有时刻使用 UTC 整秒 YYYY-MM-DDTHH:MM:SSZ。包与事件 id 全局唯一，限 1–64 位 ASCII 字母、数字、下划线或短横线，保留 BASE。

|字段|含义及限制|
|---|---|
|month, cutoff|自然月 YYYY-MM，月初 < 截止 ≤ 下月初，须可表示下月初。观察区间左闭右开|
|seats, seat_price|整数席位数、每席月价（元，精确到分）|
|included, rollover_pct|月初 BASE 整数额度，结转百分数 0–100，默认 20|
|packs|数组，可空。每项 id、kind、issued、expires、credits。类别 promo/monthly/annual/rollover/topup，有效期 [issued, expires) 与观察期相交。credits 为月初可用余额或月内新发放量，正整数|
|events|数组，可空。每项 id、at、units。时间在观察区间内且非递减，同秒按输入顺序，单位数为正整数|
|pricing|block 仅含 mode、正整数 block_size、每包价 block_price。graduated 或 volume 仅含 mode、非空 tiers 数组|
|tiers 每项|仅含 up_to 和每单位价 rate。上限为严格递增正整数，仅末档必须为 null。两类超额单价均可至 12 位小数|
|minimum, billed|整月最低消费、平台账单金额（元，精确到分）|
|commit_units|月承诺用量，正整数，独立于最低消费及赠送额度|

## 规则与边界

|项目|判定|
|---|---|
|扣减|最早到期优先，同期先发先扣，再按输入顺序（BASE 在前）。类别不覆盖日期。发放瞬间可用，到期瞬间不可用，后发包不抵历史超额|
|结转|下月初仅将 BASE 未用量 × 比例向下取整结转，其余失效。其他未到期包保留余额。下一期需自行传入结转包及有效期|
|阶梯|累计事件超额后一次计价。(前档上限, 本档上限]，graduated 分段累加，volume 全量套命中档。block 总量除以包大小向上取整，零量零费|
|账单|超额合计按 ROUND_HALF_UP 到分。席位费加超额费低于 minimum 时补足，等于或超过不补。平台减复算的绝对值 ≤ 0.01 无告警，> 0.01 报 CRITICAL INVOICE_VARIANCE|
|预警|总用量 × 月总秒数 ÷ 已过秒数，未舍入预测量 > 月承诺量的 150% 报 WARNING BILL_SHOCK，等于或低于不报|

月中账单仍按整月席位和最低消费复算，仅用量预测外推。预付包购买费视为已另结。
不处理税费、退款、多币种、席位折算、收入确认或内部成本分摊。依赖上游提供完整去重的同单位流水。

## JSON 输出

单个对象，数值统一为普通十进制字符串，省略无意义尾零。预测展示四舍五入到两位。
Markdown 提供对应的中文复核表。

- policy、disclaimer、month、cutoff、rollover_pct、tolerance、shock_pct 为参数标记、免责声明、月份、截止、结转百分数、金额容差和预警百分数。
- packs[] 含 id、kind、issued、expires、granted、used、expired、remaining，依次记录标识、类别、发放、到期、初始、已用、失效和余额。BASE 的结转量单列在顶层 rollover，月中为 null。
- ledger[] 含 id、at、units、draws、overage。draws[] 含 pack、units，按扣减次序记录。usage、overage 为总用量及总超额。
- mode、block_size（非整包为 null）、lines[] 为计价方式、包大小与计费行。每行 up_to（末档或整包为 null）、quantity（单位数或包数）、rate、exact（未舍入金额）。阶梯只列用到的档。
- seats、seat_price、seat_fee、overage_fee、minimum、shortfall、total、billed、variance 依次为席位数、单价、席位费、超额费、保底、补差、复算、平台金额和有符号差额。
- commit_units、projected_units、projected_pct 为承诺量、预计月量及承诺占比百分数。alerts[] 每项含 level、code、message，无告警时为空数组。

## 资源索引

- `engine.py` 提供命令行、额度流水、计价和报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例和 CLI 退出码。
