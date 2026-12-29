---
name: otif-dual-sourcing
display_name: "供应商齐套准交与双源分配"
version: "1.0.0"
description: "Measure order OTIF and lead-time dispersion and optimize two-source lots offline."
description_zh: "按原交期核对分批收货，比较齐套准交率和交期波动，测算双源采购及期望缺货成本。"
---
# 供应商齐套准交与双源分配

适用于供应商复盘、报价谈判及断供情景测算。全部规则、阈值及情景参数均为**拟议 / PENDING_POLICY_PARAM**。
仅作谈判辅助工具，须经专业复核，不构成最终审计结论。离线运行，使用 Python 3.10+ 标准库。

## 使用示例

在仓库根目录运行。必须二选一使用 `--demo` 或 `--input <path.json>`（路径为 `-` 时读标准输入）。
可选 `--format json|md`，默认 md。可选 `--strict-exit`。用 `-h` 或 `--help` 查看帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

以下脱敏模拟输入可作为 input.json，与演示一致。

```json
{
  "as_of":"2026-04-10","target_pct":95,"demand":100,"lot":10,"shortage_cost":8,
  "suppliers":[{"id":"A","min":20,"max":80,"price":5},
               {"id":"B","min":20,"max":80,"price":6}],
  "orders":[
    {"id":"O1","supplier":"A","ordered":"2026-04-01","due":"2026-04-05","qty":50,
     "receipts":[{"id":"R1","date":"2026-04-03","qty":20},
                 {"id":"R2","date":"2026-04-05","qty":30}]},
    {"id":"O2","supplier":"B","ordered":"2026-04-01","due":"2026-04-05","qty":40,
     "receipts":[{"id":"R3","date":"2026-04-07","qty":40}]}
  ],
  "scenarios":[{"id":"S1","probability":0.75,"capacity":{"A":100,"B":100}},
               {"id":"S2","probability":0.25,"capacity":{"A":40,"B":50}}]
}
```

整体 OTIF 为 50.00%，齐套平均 5.00 天，总体标准差 1.00 天。7 个可行方案中 A、B 各 50，
采购 550.00 元，期望缺货费 20.00 元，总计 570.00 元。B 低于目标，严格模式返回 2。

## JSON 输入

UTF-8 对象，示例中各层字段均必填，拒绝多余或重复键。ID 为 1 至 64 个 Unicode 字母数字、下划线或短横线，
区分大小写。供应商、订单、收货、情景四类 ID 各自全局唯一。日期为有效 YYYY-MM-DD。
字段名及字符串值均不得含控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。
数值可用 JSON 数字或同形字符串，采用普通十进制，整数部最多 18 位，小数部最多 6 位，无多余前导零，
不接受布尔、指数、非有限值或空白。负零归零。数量为非负整数，最大为 `999999999999999999`。
单价 `price` 和单位缺货费 `shortage_cost` 均为 0 至 `999999999999999999.99` 元（含两端），
最多两位有效小数，小数部可补零至六位。

|字段|约束|
|---|---|
|as_of、target_pct|统计日，供应商目标百分数 0 至 100|
|demand、lot、shortage_cost|正需求量、双方共用正批量、单位缺货费|
|suppliers|恰好两项，每项含 id、采购下限 min、上限 max、单价 price，min ≤ max|
|orders|1 至 10000 项，每项含 id、供应商 ID supplier、下单日 ordered、原交期 due、正原订量 qty、收货数组 receipts|
|receipts|每单 0 至 10000 项，每项含 id、收货日 date、正收货量 qty|
|scenarios|1 至 100 项，每项含 id、概率 probability（0 至 1）、capacity（以双方 ID 为键的可交付数量对象）|

## 确定性规则与边界

|判定|结果|
|---|---|
|ordered ≤ due ≤ as_of，收货从下单日起至统计日按日期非递减|同日允许，越界、倒序或累计超收为非法输入|
|原交期当日及以前累计等于原订量|命中一次，少于则未命中，逾期补齐不改判|
|每家命中订单数 × 100 低于目标 × 到期订单数|CRITICAL LOW_OTIF，等于或高于通过，比较前不舍入|
|无该供应商订单或存在未齐套订单|分别 WARNING NO_HISTORY、OPEN_ORDER，未齐套仍算入 OTIF 分母|
|输入字段及履约记录校验通过后，情景概率和小于或大于 1|CRITICAL PROBABILITY_CONFLICT，保留履约统计与告警，跳过方案计数、计算量检查和枚举|
|情景概率和等于 1|仅统计两家均至少一批、数量为批量倍数、各自满足上下限（含端点）且合计等于需求的方案，无解为 CRITICAL NO_SPLIT|
|仅当情景概率和等于 1 时检查计算量|可行方案数乘情景数（含零概率情景）超过 1000000 为非法输入，等于或低于上限时枚举全部可行方案|
|最优方案在任一正概率情景缺货|WARNING SHORTAGE，即使缺货费为零|

齐套交期取最后一笔补齐日减下单日的自然日数，仅已齐套订单参与均值与总体标准差（单样本为零）。
整体按订单等权汇总。历史表现仅作提示，未自动推断未来概率或剔除供应商。
同一物料、单位及币种下，按全额订量计采购费。每情景缺货量为需求减去双方各自分配量与产能较小值之和，
不临时调拨。最小化采购费加各情景概率乘缺货量乘单位缺货费之和，精确同价取输入首家分配较少者。
使用 Decimal，展示金额、统计百分数及均值和标准差按 ROUND_HALF_UP 保留两位，选优前不舍入。

## 报告与退出状态

Markdown 对所有显示的 ID（含告警中的 ID）逐个转义下划线，例如 `_A_` 写作 `\_A\_`，与 `A` 区分。
JSON 保留 ID 原文。

### JSON 输出

所有数字以十进制字符串输出，数量与天数明细无小数尾零。无样本的比率、均值或标准差为 null。

- title、policy、disclaimer、as_of、target_pct 分别为标题、政策标记、免责声明、统计日和目标百分数。
- orders 数组各项含 id、supplier、due、qty、by_due（到期累计）、received（统计日累计）、otif（布尔）、lead_days（未齐套为 null）。
- overall 与 suppliers 下按供应商 ID 索引的统计对象均含 orders、hits、otif_pct、completed、mean_days、std_days，依次为订单数、命中数、命中百分数、齐套数、平均天数、总体标准差。
- feasible_count 为可行方案数，暂停时为 null。best 无解或暂停时为 null，否则含 split（供应商 ID 到数量）、shortages（情景 ID 到缺货量）、purchase、expected_charge、total。
- alerts 数组每项含 level、code、message。输入无效返回 1 并写标准错误。有效输入默认返回 0，严格模式有 CRITICAL 返回 2，只有 WARNING 或无告警返回 0。

## 资源索引

- `engine.py` 实现 CLI、模拟数据及中英文标识的计算报告。
- `test_engine.py` 覆盖规则边界、输入校验和命令行退出状态。
