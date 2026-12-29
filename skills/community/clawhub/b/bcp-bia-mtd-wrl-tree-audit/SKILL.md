---
name: bcp-bia-mtd-wrl-tree-audit
display_name: "企业业务连续性计划（BCP）影响分析（BIA）、最大可容忍中断（MTD）与依赖树冲突审计器"
version: "1.0.0"
description: "Audit recovery dependencies, cumulative outage impacts, vendor single points of failure and drill readiness."
description_zh: "对照业务流程的 MTD 与 RPO，检查多层依赖、累计中断损失、单点供应商及演练记录。"
---
# 业务连续性依赖审计

适用于 ISO 22301 相关 BCP 复核、BIA 更新及供应商切换演练准备。
仅作辅助分析，不构成最终审计、ISO 22301 认证或监管结论。
所有分级、严重度及演练期限均为拟议 / PENDING_POLICY_PARAM，须由使用方确认。

## 使用示例

Python 3.10+，在技能目录内运行。将下方 JSON 保存为 UTF-8 的 case.json。

```sh
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
输入无效、参数错误、告警路径总量超限、读写错误或内存不足时返回 1，错误信息写入标准错误。
JSON 和 Markdown 报告写入并刷新标准输出成功后，默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。
下游提前关闭管道等原因导致报告写入或刷新失败时，标准错误提示 `[ERROR] 标准输出写入失败`，无论是否使用 `--strict-exit` 或 Python 的 `-u`，均返回 1。此时下游可能仅收到部分报告。

```json
{
  "as_of": "2026-01-01",
  "tier_limits": [10000, 100000, 1000000],
  "processes": [{
    "id": "PAY", "mtd_h": 4, "work_recovery_h": 1, "rpo_h": 1,
    "depends_on": ["APP"],
    "revenue_loss_per_h": "2000.25", "sla_penalty_per_h": 100,
    "regulatory_exposure_per_h": 50,
    "tabletop": "2025-01-01", "failover": "2025-12-01"
  }],
  "components": [
    {"id": "APP", "kind": "application", "rto_h": 3, "rpo_h": 1, "depends_on": ["AUTH"]},
    {"id": "AUTH", "kind": "vendor", "rto_h": 24, "rpo_h": 2, "depends_on": [],
     "single_vendor": true, "alternate_supplier": false, "manual_workaround": false}
  ]
}
```

示例 72 小时合计 154818.00 元，Tier 1。`PAY` → `APP` → `AUTH` 触发 MTD_CONFLICT、RPO_CONFLICT 和 VENDOR_SPOF，严格模式返回 2。

## 输入 JSON

输入为 UTF-8 JSON，可带 BOM。除 tier_limits 外全部必填，拒绝未知字段和重复键。字段名和字符串值均不接受 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括转义后解码得到的控制字符。
数值为普通十进制数或数字串，非负，整数部分最多 15 位，小数最多 6 位，禁用指数、布尔值和非有限数，负零归零。
日期为 YYYY-MM-DD。ID 区分大小写，全局唯一，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，禁用 NaN、Inf、Infinity（忽略大小写）。请仅用脱敏代号。

|位置|字段与约束|
|---|---|
|根|as_of 审计日，processes 流程数组 1–100 项，components 组件数组 1–2000 项|
|根|tier_limits 可选，三个严格递增正数，默认同示例，单位元|
|流程和组件|id，rpo_h 可容忍数据损失小时数，depends_on 为不重复的组件 ID 数组，最多 64 项，流程不可为空|
|流程|mtd_h 最大中断小时数须大于零，work_recovery_h 为技术恢复后业务复工耗时（小时）|
|流程|revenue_loss_per_h、sla_penalty_per_h、regulatory_exposure_per_h 分别为收入损失、SLA 罚金、监管敞口的每小时估计金额（元）|
|流程|tabletop、failover 分别为最近桌面推演和故障切换日期，不晚于审计日，无记录填 null|
|组件|rto_h 恢复目标小时数，kind 限 application、infra、cloud、vendor、facility|
|仅 vendor|single_vendor 单一供应商、alternate_supplier 有备选供应商、manual_workaround 有人工替代，均为 JSON 布尔值|

依赖方向从流程指向支持组件，允许跨层共享。拒绝环路、未知引用及无流程覆盖的组件。
按输入顺序广度优先，每个流程对每个可达组件检查一次，保留首条最短路径。

### 告警路径总量上限

JSON 和 Markdown 共用同一限制。整份报告所有 `alerts[].path` 的长度之和最多为 **250000**，恰好达到上限时通过。
每条路径都计入流程 ID 和沿途全部组件 ID。多个流程共享组件或同一节点触发多条告警时逐条计数，演练告警每条计 1，WARN 和 CRITICAL 均计入。无告警的检查项不占用此额度。
例如，一个流程依赖 400 个串联组件且每个组件触发三条告警，仅这些路径就占用 3 × (2 + … + 401) = 241800 个 ID。两个流程共享该链时超限。
引擎在收录每条告警前检查总量，完成审计后才分段输出。超限时不截断路径、不输出部分报告，即使使用 `--strict-exit` 也返回 1。

## 规则与边界

|判据（拟议 / PENDING_POLICY_PARAM）|结果|
|---|---|
|组件 rto_h + 流程 work_recovery_h > 流程 mtd_h|CRITICAL MTD_CONFLICT，相等通过|
|组件 rpo_h > 流程 rpo_h|CRITICAL RPO_CONFLICT，相等通过|
|各时点总额与 tier_limits 的 a、b、c 比较|低于 a 为 Tier 3，[a,b) 为 Tier 2，[b,c) 为 Tier 1，达到 c 为 Tier 0|
|72 小时 Tier 0 或 Tier 1，且 vendor 为单一来源，备选和人工替代均无|CRITICAL VENDOR_SPOF|
|距审计日超过 365 天或无记录|关键流程（Tier 0、1）为 CRITICAL，其他为 WARN，恰好 365 天通过|

分别计算 1、4、24、72 小时的累计金额。每项小时费率乘中断小时数，以 Decimal ROUND_HALF_UP 舍入到分后相加。
各时点独立，不重复累加。流程取 72 小时分级。假设费率恒定，未模拟罚金阶梯、并行流程损失重叠、串行恢复调度或备份容量。

## 输出 JSON 与 Markdown

所有数值以普通十进制字符串输出，金额结果固定两位。Markdown 展示同一批结果。
Markdown 在流程标题、告警路径和依赖表的“上游”“组件”两列中，将每个 ID 单独包在反引号内，按行内代码显示。这样渲染后仍可区分 `R-_PAY_` 和 `R-PAY`。JSON 中的 ID 保留原值。

- 根含 policy（拟议标识）、disclaimer（辅助声明）、as_of、tier_limits、drill_limit_days、processes 和 alerts。
- processes[] 含 id、mtd_h、work_recovery_h、rpo_h、tier（Tier 0 至 Tier 3）、impacts、checks、drill_days。
- impacts[] 含 hours、revenue_loss、sla_penalty、regulatory_exposure、total、tier。
- checks[] 含 id、kind、parent_id（路径上前一节点）、rto_h、recovery_h（含复工）、rpo_h。
- drill_days 含 tabletop、failover，值为间隔天数或 null。
- alerts[] 含 level（WARN 或 CRITICAL）、code、path（从流程起的 ID 数组）、message。演练代码为 TABLETOP_OVERDUE、FAILOVER_OVERDUE、TABLETOP_MISSING、FAILOVER_MISSING，其他代码见表。无告警时为空数组。

## 资源索引

- `engine.py` 提供离线 CLI、内置脱敏数据与报告。
- `test_engine.py` 提供 unittest 回归测试，含本文输入示例和共享长链边界。CLI 测试在进程内运行，使用内存输入和真实的操作系统管道，覆盖读端提前关闭时两种格式、默认缓冲与无缓冲、严格与普通模式的退出码，无需临时文件或子进程。
