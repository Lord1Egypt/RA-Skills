---
name: warmup-bounce-complaints
display_name: "邮件预热与投诉率预警"
version: "1.0.0"
description: "Rebuild daily email batches and check rolling rates and next-day limits offline."
description_zh: "离线合并邮件批次，按滚动硬退信率和投诉率核对次日发送上限。"
---
# 邮件预热与投诉率预警

适用于单一发送流的预热复盘和次日排量。所有规则、阈值及示例均为 **拟议 / PENDING_POLICY_PARAM**。
仅为离线辅助工具，须经专业复核，不构成最终审计结论或发送授权。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为本地 `input.json`。

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "policy": {
    "window_days": 2, "min_sent": 100, "min_eligible": 90,
    "hard_pause_pct": 2, "complaint_pause_pct": "0.3",
    "growth_pct": 20, "daily_cap": 125, "pause_days": 2
  },
  "batches": [
    {"id":"A","date":"2026-01-01","sent":60,"hard":1,"soft":2,"excluded":2,"complaints":0},
    {"id":"B","date":"2026-01-01","sent":40,"hard":0,"soft":0,"excluded":0,"complaints":0}
  ]
}
```

示例投递 97，可评估 95，硬退信率 1.000000%，投诉率 0.000000%，次日 2026-01-02 上限 120，退出 0。
内置演示依次出现 WARNING、OK、CRITICAL，严格模式退出 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h/--help` 查看帮助。
有效输入默认退出 0。加 `--strict-exit` 后任一日 CRITICAL 退出 2，否则 0。参数或输入无效退出 1，错误写入标准错误。

## JSON 输入

UTF-8，可带 BOM。对象字段全部必填，拒绝重复键和额外字段。数字可用 JSON 数或同形字符串，
限普通十进制、最多 40 个字符，禁止指数、非有限值、布尔值、空白和多余前导零。负零归零。
整数允许全零小数部分。计数范围 0 至 999999999999999999。百分数单位为百分之一，最多六位小数。

顶层仅含 policy 对象及 batches 非空数组。policy 字段如下。

|字段|含义与范围|
|---|---|
|window_days|含当日的滚动天数，整数 1 至 366|
|min_sent / min_eligible|发送量和可评估投递量各自的最低样本，正计数|
|hard_pause_pct / complaint_pause_pct|硬退信及投诉暂停线，均大于 0 且不超过 100|
|growth_pct|增长百分数，0 至 100，20 表示增长 20%|
|daily_cap|次日封数上限，正计数|
|pause_days|触线后暂停天数，整数 1 至 366|

每条批次包含以下字段。

|字段|含义|
|---|---|
|id|全局唯一，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|date|统一业务时区的 YYYY-MM-DD，非递减且连续，末日须有可表示的次日|
|sent|实际发送封数|
|hard / soft|互斥的硬退、软退封数|
|excluded|投递中不可监测投诉的封数|
|complaints|可评估投递中发生投诉的邮件封数，按邮件去重|

每天可有多个批次，无发送日填零批次。逐批计算 delivered = sent − hard − soft，
eligible = delivered − excluded，要求 0 ≤ complaints ≤ eligible ≤ delivered。冲突视为无效输入。
同日按字段求和。窗口未满时使用已有日期，按窗口合计计算，硬退信率为 hard / sent × 100%，
投诉率为 complaints / eligible × 100%。各自分母达到最低样本才计算，按未舍入比率判定。

## 决策边界（拟议 / PENDING_POLICY_PARAM）

|条件（按优先级）|结果|
|---|---|
|任一有效比率 ≥ 对应暂停线|CRITICAL，PAUSE，次日 0，重置剩余暂停日为 pause_days|
|未触线但前日剩余暂停日减一后仍 > 0|CRITICAL，PAUSE，次日 0|
|无暂停，任一分母 < 对应最低样本|WARNING，HOLD，维持当日 sent|
|两个分母均 ≥ 最低样本且比率均 < 暂停线，无暂停|OK，RAMP，当日 sent × (1 + growth_pct / 100)|

初始剩余暂停日为 0，每个未触线日递减至最低 0。封数按 ROUND_HALF_UP 取整后再限制到 daily_cap。
仅依据输入历史推算，不校验历史执行情况。停发后当日量为零时不会自动重启，须人工复核。
假设退信已结算，投诉已归属原发送日。无法核实漏报、跨批重复或窗口开始前的暂停状态。

## JSON 输出

所有数值输出为普通十进制字符串，计数无小数，计算出的百分比按 ROUND_HALF_UP 保留六位。

- 顶层 title、policy_tag、disclaimer 为标题、拟议标记及声明。policy 回显规范化的全部策略字段。
- daily 为日期升序数组。顶层 next_date 为末日次日，next_volume 和 status 取末行值。
- daily 每行含 date、sent、hard、soft、excluded、complaints、delivered、eligible、rolling、
  pause_remaining（从次日起的剩余暂停日）、status、action、next_volume（次日上限）。状态与动作见边界表。
- rolling 含窗口合计 sent、hard、eligible、complaints 及 hard_bounce、complaint 两个指标对象。
  每个指标含 rate_pct 和 status。样本不足为 null 和 WARNING，否则为百分数字符串及 OK 或 CRITICAL。

## 资源索引

- `engine.py` 提供离线 CLI、演示和中文报告。
- `test_engine.py` 覆盖输入、边界、滚动计算及退出码。
