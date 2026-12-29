---
name: data-dag-sla-blast-radius
display_name: "数据流水线 DAG 端到端新鲜度 SLA 关键路径与上游延迟爆炸半径（Blast Radius）审计器"
version: "1.0.0"
description: "Audit batch DAG integrity, freshness paths, downstream delay propagation and retry budgets offline."
description_zh: "离线复核批次依赖、报表及特征新鲜度、上游延迟传播与重试预算。"
---
# 数据流水线 DAG 新鲜度审计

适合编排变更评审、ETL 故障演练和报表上线前检查。仅为辅助测算工具，不构成最终审计结论或实际履约证明。
截止时间、间隔、重试配置、扇出阈值和延迟场景均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录内使用 Python 3.10+，无需安装依赖。将下例保存为 `batch.json`。

```json
{
  "hub_threshold": 3,
  "nodes": [
    {"id":"raw","upstream":[],"schedule":"07:00","p50":10,"p95":20,"interval":60,"retries":2,"backoff":5},
    {"id":"board","upstream":["raw"],"schedule":"07:30","p50":15,"p95":30,"interval":60,"retries":0,"backoff":0,"deadline":"08:00","tier1":true}
  ]
}
```

```bash
python -X utf8 engine.py --input batch.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件无预警，board 的 P50、P95 分别为 07:45:00.000、08:00:00.000。
raw 推迟 30 分钟时，调度等待吸收 10 分钟，board 推迟 20 分钟并新增超期。
内置演示另含预算超限、看板超期和扇出预警，严格模式返回 2。

- `--demo` 与 `--input PATH` 必选其一。输入为 UTF-8 JSON，可带 BOM，路径 `-` 表示标准输入。
- `--format json|md` 默认 md。可用 `-h` 或 `--help` 查看参数。
- 有效输入默认返回 0。加 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARN 或无预警返回 0。参数、文件或数据无效返回 1，错误写入标准错误。

## JSON 输入

对象拒绝未知键和重复键。根对象必填 `nodes`（1 至 500 个节点），可选 `hub_threshold`（整数 2 至 500，默认 3）。
数字接受十进制数或数字字符串，整数部分 1 至 7 位，小数最多 3 位，范围 0 至 1000000（另有限制时取交集），允许负零，拒绝布尔值、指数和非有限数。时长单位为分钟。

|节点字段|含义及约束|
|---|---|
|id|唯一且区分大小写，ASCII 字母开头，后接至多 47 个 ASCII 字母、数字或下划线，保留字 nan、inf、infinity 不分大小写|
|upstream|直接上游 ID 数组，最多 500 项，不可重复，源节点填空数组|
|schedule|本批最早启动时刻，HH:MM，24 小时制。跨日可加前缀，如 +1 00:15，天数 1 至 99 无前导零|
|p50, p95|两组运行时长，p50 ≤ p95|
|interval|正数，调度间隔|
|retries, backoff|重试次数（整数）及每次退避时长|
|deadline|可选，与 schedule 同格式且不早于本节点 schedule。填写即声明交付目标，可为中间节点|
|tier1|可选布尔值，默认 false。一级报表、看板或 ML 特征填 true，必须有 deadline|

## 规则与边界

每个依赖都必须满足。按拓扑序分别计算 P50、P95，完成时刻为本节点调度与全部上游完成时刻的最大值加本节点运行时长。
调度严格晚于全部上游时，关键路径从本节点重新开始。相等时保留上游，多个最晚上游并列取 ID 字典序最小者。
使用 Decimal 和 ROUND_HALF_UP，按原值比较，输出时间精确至毫秒。

|条件|结果|
|---|---|
|缺失引用、节点在环内（含自环）、无直接下游且无 deadline（含孤立节点）|分别触发 CRITICAL MISSING_UPSTREAM、CYCLE、UNUSED_SINK|
|P95 完成早于或等于截止时间 / 晚于截止时间|通过 / CRITICAL SLA_MISS|
|p95 + retries × backoff 小于或等于 interval / 大于 interval|通过 / CRITICAL RETRY_OVERRUN|
|直接下游数小于 / 大于等于 hub_threshold|无提示 / WARN FANOUT_HUB|

依次将每个源点自身的 P95 完成推迟 30、60、120 分钟，逐场独立重算下游。汇合取最晚到达，等待可吸收延迟。
影响范围排除注入点，路径汇合只计一次。假设场景不改变基线告警或退出码。

## JSON 输出

- 根对象含 `title`、`policy`、`disclaimer`（字符串）、`hub_threshold`（整数）、`graph_valid`（布尔）、`alerts` 和按 ID 排序的 `nodes` 数组。
- `alerts[]` 含 `level`（WARN 或 CRITICAL）、`code`、`id`、`message`、`refs`（缺失上游 ID 数组，其余为空）。
- `nodes[]` 含 `id`、`tier1`、`schedule`、`deadline`、`finish_p50`、`finish_p95`（时间为 HH:MM:SS.sss，跨日加 +天数 前缀），`path_p50`、`path_p95`（含自身的 ID 数组）。
- 同一节点还含 `slack_min`（截止减 P95 完成）、`budget_min`、`interval_min`（十进制字符串），`fanout`、`downstream_count`（直接、传递下游整数计数），`downstream_tier1`（可达一级 ID 数组）及 `simulations`。
- `simulations[]` 含 `delay_min`（字符串）、`shifts_min`（实际推迟的下游 ID 到正分钟数字符串的映射）、`delayed_tier1`、`new_misses`（实际推迟的一级 ID、从达标变超期的全部目标 ID 数组）。
- 无截止时间时 deadline 和余量为 null。环或缺失引用使 graph_valid 为 false，全部 simulations 为 null，受阻节点的完成、路径、余量为 null。结构计数按已知边计算。未使用末端本身不阻断计算。

## 局限与资源索引

同一时区单批次，无资源排队、周期补跑或时区切换。P95 场景不代表联合分布的真实分位数。预算单独核对，不加入基线耗时。高扇出仅提示潜在单点，未验证冗余或实际故障。
输入须事先脱敏，程序仅离线读取指定输入并向标准流输出。

- `engine.py` 提供命令行与内置演示。
- `test_engine.py` 提供标准库单元测试和命令行回归验证。
- `SKILL.md` 提供参数、判定规则及示例。
