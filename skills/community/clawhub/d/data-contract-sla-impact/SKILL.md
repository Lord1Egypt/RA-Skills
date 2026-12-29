---
name: data-contract-sla-impact
display_name: "数据契约（Data Contract）新鲜度、行量突变、Schema 破坏与下游业务影响分值审计器"
version: "1.0.0"
description: "Audit daily delivery, volume, schema and null budgets, score downstream impact and summarize team reliability."
description_zh: "按日审计表或流的交付契约，估算消费者影响分、抵扣金额和团队近 30 日达标率。"
---
# 数据契约 SLA 审计

适用于每日批次交付后复盘或流的日汇总。所有阈值、权重、分级、抵扣与配置均为**拟议 / PENDING_POLICY_PARAM**。
本工具仅辅助审计，结果不构成最终审计结论或实际赔付依据。

## 使用示例

在仓库根目录运行，Python 3.10+。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一。`--format json|md` 默认 json，`-h/--help` 查看帮助。
有效输入默认退出 0。加 `--strict-exit` 后仅 CRITICAL 退出 2。参数或输入错误退出 1，错误写入 stderr。

```json
{
  "delivery_date": "2026-05-01",
  "slo_floor_pct": "95",
  "credit_per_point": "10.00",
  "consumers": [{"id": "Billing", "tier": "T1"}],
  "contracts": [{
    "id": "ledger", "owner": "core",
    "sla_cutoff": "2026-05-01T08:00:00Z",
    "actual_arrival": "2026-05-01T08:00:01Z",
    "rows": 100, "rows_14d": [100,100,100,100,100,100,100,100,100,100,100,100,100,100],
    "tolerance_pct": 20, "breaking_schema": false,
    "null_rows": 1, "null_budget_pct": 1,
    "subscribers": ["Billing"],
    "passed_29d": [true,true,true,true,true,true,true,true,true,true,
                   true,true,true,true,true,true,true,true,true,true,
                   true,true,true,true,true,true,true,true,true]
  }]
}
```

示例仅迟到 1 秒，WARNING，影响 5 分，抵扣 50.00 元，团队 29/30 达标（96.67%），严格模式退出 0。

## 输入约束

仅接受示例字段，不允许重复键。除下表注明默认值的字段外均必填。
数值可用普通十进制数或同形字符串，非负，整数部分 1–24 位，小数最多 6 位，拒绝指数、布尔值和非有限值。
计数须为整数值，单价精确到分，允许多余尾零。百分数范围 [0,100]，1 表示 1%。
ID 和 owner 限 1–64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字，区分大小写。

|位置|字段与约束|
|---|---|
|根|delivery_date 为 YYYY-MM-DD；slo_floor_pct 默认 95；credit_per_point 每分元数默认 10|
|consumers 数组|可空；id 唯一，tier 取 T1、T2、T3，权重依次为 5、3、1|
|contracts 非空数组|每份日契约 id 唯一，owner 为团队标识；subscribers 为已登记消费者 ID 数组，可空且不可重复|
|契约时间|sla_cutoff、actual_arrival 使用 YYYY-MM-DDTHH:MM:SSZ；截止日等于交付日，到达不得早于交付日 UTC 零时，允许跨日迟到|
|契约行量|rows 当前行数；rows_14d 为此前 14 个连续日的行数，最早在前；tolerance_pct 默认 20|
|契约质量|breaking_schema 为上游判定的布尔值；null_rows 为命中空值的去重行数，不超过 rows；null_budget_pct 默认 1|
|契约历史|passed_29d 为此前 29 个连续日的布尔数组，最早在前，true 表示当天四项全通过|

## 判定边界

|条件|结果|
|---|---|
|实际到达 ≤ 截止|通过，晚于截止报 LATE / WARNING|
|中位数 M 为排序后第 7、8 项均值，变化率为 (rows−M)×100/M|低于 −30% 报 DROP，高于 +200%（超过 3M）报 SPIKE，均为 CRITICAL，优先于容差|
|其余非零基线，包括恰好 −30% 或 +200%|变化率绝对值严格超过容差报 VOLUME / WARNING，等于容差通过|
|M 为零|变化率为空，当前正行数报 ZERO_BASE / WARNING，仍为零则行量通过|
|breaking_schema 为 true|BREAKING_SCHEMA / CRITICAL|
|null_rows×100 > rows×预算|NULL_BUDGET / WARNING，等于预算通过，空表占比为空且此项通过|

每份契约仅对异常计分，WARNING 每项 1 分，CRITICAL 每项 3 分，合计乘订阅权重之和。
无异常为 OK。有严重项或得分 ≥10 为 CRITICAL，其余异常为 WARNING。
无订阅时得分为零，保留原始异常。抵扣为分数乘单价，同一消费者订阅多份异常契约时逐份计算。

团队汇总每份契约历史通过次数及当日无异常次数，分母为契约数乘 30。低于下限另报 WARNING，等于下限通过。
总状态取最高级，团队预警不追加抵扣。判定使用未舍入值，展示比率与金额按 ROUND_HALF_UP 保留两位。

## JSON 输出

- 根对象含 policy、disclaimer、delivery_date、slo_floor_pct、credit_per_point、contracts、teams、total_credit（抵扣合计）、status（OK、WARNING 或 CRITICAL）。
- contracts 按输入顺序返回 id、owner、sla_cutoff、actual_arrival、rows、median_14d、tolerance_pct、change_pct、null_rows、null_pct、null_budget_pct、findings（异常码到等级的对象）、affected（受影响消费者 ID 到 tier 的对象）、impact_score、severity、credit。
- teams 按首次出现顺序返回 owner、passed、checks、attainment_pct、below_slo（布尔值）。全部数值为十进制字符串，分母为零时 change_pct 或 null_pct 为 JSON null。

## 局限与资源索引

历史数组按位置解释，调用方负责日期连续性和真实性。仅处理已有实际到达时间的日批次。
行量激增仅提示重复风险。工具不解析线协议、不逐行验证数据，也不推断未登记的间接依赖。

- [engine.py](engine.py) 提供离线 CLI、脱敏演示和中文报告。
- [test_engine.py](test_engine.py) 覆盖边界、异常输入与命令行回归。
