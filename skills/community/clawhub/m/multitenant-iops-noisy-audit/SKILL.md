---
name: multitenant-iops-noisy-audit
display_name: "多租户共享数据库/存储 IOPS 突发配额、吞吐饥饿与嘈杂邻居（Noisy Neighbor）审计器"
version: "1.0.1"
description: "Audit shared storage guarantees, simulate burst credits and estimate isolation relief offline."
description_zh: "离线审查共享数据库与块存储保底超售、积分限流及一级租户延迟争用，输出独享分片或卷建议。"
---
# 多租户共享存储审计

适用于扩容前核验、峰值复盘和租户迁移评估。仅作辅助工具，非最终审计结论。
全部安全上限、默认及自定义阈值均为**拟议 / PENDING_POLICY_PARAM**，不代表合同或服务承诺。

## 使用示例

Python 3.10+，在仓库根目录执行。将下方 JSON 保存为自选输入文件 `sample.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必须二选一。`--format json|md` 默认 md，`-h/--help` 查看帮助。
输入或参数无效返回 1。有效报告默认返回 0，加 `--strict-exit` 后存在 CRITICAL 返回 2，否则仍为 0。
内置演示严格模式返回 2。下例仅 A 占比过高，B 延迟等于阈值，返回 0，提示 HIGH_SHARE。

```json
{
  "safe_iops": 1000, "safe_mbps": 100,
  "share_cap_pct": 60, "latency_limit_ms": 20,
  "tenants": [
    {
      "id": "A", "tier1": false, "uncapped": true,
      "min_iops": 500, "min_mbps": 50, "actual_iops": 700, "latency_ms": 8,
      "capacity_io": 400, "initial_io": 400,
      "timeline": [{"end_s": 2, "demand_iops": 700}, {"end_s": 4, "demand_iops": 300}]
    },
    {
      "id": "B", "tier1": true, "uncapped": false,
      "min_iops": 500, "min_mbps": 50, "actual_iops": 300, "latency_ms": 20,
      "capacity_io": 0, "initial_io": 0,
      "timeline": [{"end_s": 4, "demand_iops": 300}]
    }
  ]
}
```

## 输入约定

UTF-8 JSON 对象，可带 BOM。各层拒绝重复键和额外字段，除注明可选外全部必填。
键名和字符串值均拒绝 C0、DEL、C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括转义后解码出的字符。
数值为普通十进制 JSON 数或字符串，整数部分 1–13 位，小数最多 6 位，范围 0 至 10¹²，
允许负零。数值字符串须全匹配 `-?[0-9]{1,13}(?:\.[0-9]{1,6})?`。数值字段拒绝布尔值、
指数形式（含 JSON 数和字符串）及非有限值。无效输入在标准错误输出中给出 `[ERROR]` 提示，不生成报告。

|层级|字段|约束|
|---|---|---|
|根|safe_iops, safe_mbps|正数，同池安全上限，带宽单位 MB/s|
|根|share_cap_pct, latency_limit_ms|可选，拟议 / PENDING_POLICY_PARAM，分别默认 60、20，前者 (0,100]，后者正数|
|根|tenants|1–100 个同池租户，实测值来自同一观察窗口|
|租户|id|唯一脱敏代号，正则 `[A-Z][A-Z0-9_-]{0,31}` 全匹配|
|租户|tier1, uncapped|布尔值，分别表示一级租户、无独立硬性 IOPS 上限|
|租户|min_iops, min_mbps|保底 IOPS、保底 MB/s|
|租户|actual_iops, latency_ms|观察窗口实测 IOPS、同口径延迟毫秒|
|租户|capacity_io, initial_io|桶容量和初始积分，后者不超过前者，1 积分抵 1 次 IO|
|租户|timeline|1–1000 个连续模拟区间，与实测快照独立|
|区间|end_s, demand_iops|从 0 秒开始，绝对结束秒严格递增，段内需求恒定|

## 判定边界与模型

|条件|小于|等于|大于|
|---|---|---|---|
|保底合计与对应安全上限|通过|通过|CRITICAL，OVERSOLD_IOPS 或 OVERSOLD_MBPS|
|段净消耗与期初余额|正常|恰好用尽|CRITICAL，CREDIT_THROTTLE|
|无上限租户实际份额与占比阈值|通过|通过|检查其他一级租户|
|上述检查中其他一级租户延迟与延迟阈值|未超标|未超标|存在任一超标即 CRITICAL，NOISY_NEIGHBOR|

- 超占比但没有其他一级租户超延迟时提示 WARN，HIGH_SHARE。以未舍入数交叉相乘比较占比。
- 净消耗 = (需求 − 保底 IOPS) × 段长。余额减净消耗并限制在零至容量之间，低谷自动回补。
  正缺口为净消耗减期初余额，限流起点为段首秒加期初余额除以超额速率。
- 实际份额为实测 IOPS 占总量百分比。应得份额先分保底再均分剩余安全容量，超售时按保底比例分配。
  设实际份额比例为 a/b，应得份额比例为 c/d。差值（百分点）按 `100 × (a × d − c × b) / (b × d)`
  先通分相减，再做除法和舍入。例如精确差值 ±7.0000005 分别输出 7.000001 和 -7.000001。
  Jain 指数 = 实测总量平方 / (租户数 × 各实测值平方和)，含空闲租户。总量为零时实际份额、差值及指数均为 null。
- 仅对 NOISY_NEIGHBOR 按实测 IOPS 降序、同值按 ID 升序提出独立隔离方案。
  预计降低毫秒 = 其他受影响一级租户超阈值毫秒 × 迁出租户实际份额比例。各情景不可相加。
  共现不证明因果，需压测验证。未模拟跨卷调度、带宽瞬时限速、数据库连接池或接口限流。
  安全上限是规划值，实测可越过。模拟按各桶独立兑现保底，超售时不能据此保证交付。

## JSON 与 Markdown 输出

JSON 数值均为无指数十进制字符串，布尔值保留原类型。份额、百分点差值、Jain 指数、限流时刻及估算延迟
分别按 ROUND_HALF_UP 保留至多 6 位小数，去除小数末尾的零。积分余额和缺口保留精确值。
Markdown 汇总相同判定，null 显示为“无”。风险提示、两张表及隔离方案中的租户 ID 将下划线写为 `\_`，
渲染后保留原字符（如 `A-__X__` 与 `A-X` 仍可区分）。JSON 中的 ID 和消息保留原文。

- 根对象含 policy（拟议标识）、disclaimer（辅助工具声明）、safe_iops、safe_mbps、share_cap_pct、
  latency_limit_ms、guaranteed_iops、guaranteed_mbps（保底合计）、actual_iops（实测合计）、
  jain_index、tenants、alerts、plan。
- tenants[] 保留租户输入字段，增加 actual_pct、fair_pct、gap_pp（实际减应得，百分点）。
  timeline[] 保留区间输入字段，增加 balance_io（期末）、denied_io（缺口）、throttle_at_s（未限流为 null）。
- alerts[] 含 level（WARN 或 CRITICAL）、code（上表及说明中的代码）、message（中文依据）。
- plan[] 含 id、action、freed_iops（迁出实测量）、victims[]。每项受影响租户含 id、relief_ms、projected_ms（预计剩余延迟）。

## 资源索引

- `engine.py` 离线命令行与内置脱敏演示。
- `test_engine.py` 边界、输入、文档示例及命令行回归测试。
