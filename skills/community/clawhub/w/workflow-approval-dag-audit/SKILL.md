---
name: workflow-approval-dag-audit
display_name: "政企动态审批流 DAG 死循环检测、孤立节点、越权自审与限时督办 SLA 路径核验器"
version: "1.0.0"
description: "Audit approval graphs for cycles, role conflicts, missing reviews and longest-path SLA breaches."
description_zh: "对审批流定义进行全图结构检查，并按本次金额核验职责分离、复核路径与总时限。"
---
# 审批流静态核验

适用于流程发布前检查、金额分支变更回归与督办时限复核。仅作静态辅助核验，不构成最终审计结论。所有金额门槛、路由边界、节点耗时、总时限和角色规则均为**拟议 / PENDING_POLICY_PARAM**，须由项目方确认。

## 调用

在仓库根目录运行，使用 Python 3.10+ 标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input workflow.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 查看帮助。有效输入默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，只有 WARNING 或无告警返回 0。参数、文件或输入无效时返回 1，错误写 stderr。演示含正常复核、自审绕审、超时及孤立节点，前两条命令分别返回 2、0。

## 输入示例 workflow.json

```json
{
  "amount": "10000",
  "high_amount": 10000,
  "sla_hours": "8",
  "nodes": [
    {"id":"S","type":"start","role":"requester"},
    {"id":"F","type":"approval","role":"finance","hours":"3.25"},
    {"id":"R","type":"approval","role":"risk","hours":"4.75"},
    {"id":"E","type":"end"}
  ],
  "edges": [
    {"from":"S","to":"E","max_amount":10000},
    {"from":"S","to":"F","min_amount":10000},
    {"from":"F","to":"R"},
    {"from":"R","to":"E"}
  ]
}
```

UTF-8 JSON 对象，可带 BOM。所有层级拒绝重复键、额外字段。示例五个顶层字段均必填。

|字段|类型与约束|
|---|---|
|amount|本次金额，元，非负|
|high_amount|高金额门槛，元，正数|
|sla_hours|审批总时限，小时，正数|
|nodes|1 至 5000 个节点。每项必填唯一 id 和 type。start 另必填发起 role，approval 另必填审批 role 和非负 hours（小时）。gateway 与 end 无其他字段。仅 approval 计时|
|edges|0 至 20000 个有向边对象。必填 from、to，均引用已有 id，同向节点对唯一。可选 min_amount（默认 0 元）、max_amount（缺省无上限），非负且上限严格大于下限|

id 和 role 为区分大小写的 1 至 64 字符串，首字符为英文字母或汉字（一至鿿），后续还可用 ASCII 数字、下划线和连字符。请使用脱敏标识。数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 15 位，小数最多 2 位，拒绝布尔值、指数、非有限值。负零归零，Decimal 使用 ROUND_HALF_UP，超精度输入直接拒绝。

## 判定边界

|条件|输出规则|
|---|---|
|全图 start 数为 0、1、超过 1|MISSING_START、正常核验、MULTIPLE_START。仅唯一发起点执行本次金额检查|
|全图无 end，或 start 有入边、end 有出边|分别为 MISSING_END、START_INCOMING、END_OUTGOING。金额检查到 end 即止|
|忽略金额过滤的全图|深度优先搜索每条回边报 CYCLE（含自环和孤立环）。从所有 start 均不可达报 ORPHAN。非 end 无出边报 DEAD_END|
|金额小于下限、等于下限、达到或超过上限|依次为禁用、启用、禁用。所有匹配边均可能执行。可达非终态有边但均禁用报 ROUTE_GAP，无可达终态报 NO_COMPLETION|
|可达 approval 的 role 与 start 的 role 完全相同|SELF_APPROVAL，即使后续不能完成也检查|
|amount 小于、等于、大于 high_amount|低于免查，等于或超过时每条完整路径都须包含 finance 与 risk 两类审批，顺序不限。分别移除对应审批后仍能完成则报 BYPASS_FINANCE 或 BYPASS_RISK，各给一条证据|
|有效起点可达且可通往终态的子图含环|SLA_CYCLE，耗时未知。其他区域的环仍报 CYCLE，但不影响完整路径计时|
|完整路径累计 hours 小于、等于、大于 sla_hours|仅大于报 SLA_EXCEEDED。拓扑计算最长前缀和后缀，按边相加，每条可能超时的边报告一次，含共享边|

仅 ORPHAN 为 WARNING，其他均为 CRITICAL。并列最长终态选 nodes 中最先出现者，并列前驱保留按 edges 顺序入队的拓扑遍历中先得到的结果。

## JSON 输出

示例命令第三条返回 0，输出如下。

```json
{
  "policy": "拟议 / PENDING_POLICY_PARAM",
  "disclaimer": "仅作静态辅助核验，不构成最终审计结论。",
  "amount": "10000",
  "high_amount": "10000",
  "sla_hours": "8",
  "worst_hours": "8",
  "critical_path": ["S","F","R","E"],
  "alerts": []
}
```

policy 和 disclaimer 为固定声明。amount、high_amount、sla_hours 回显规范化数值，worst_hours 为最长完整路径小时数，均用去掉小数末尾零的十进制字符串。critical_path 为该路径的 id 数组。起点不唯一、无完整路径或有效起终子图有环时分别返回 null 和空数组。

alerts 为对象数组，每项含 level（严重度字符串）、code（上表代码）、message（中文说明字符串）、nodes（id 数组，表示相关节点、回边、超时边或绕审路径，无定位时为空）。

## 局限

单次仅核验一个金额，结构环可能涉及互斥区间。请按边界分别复核。分支按可选路径处理，不模拟并行会签同步、日历、动态表达式、身份代理或实际运行日志。角色相等只反映配置冲突，无法证明具体人员的行为。
