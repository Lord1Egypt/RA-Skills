---
name: graph-spof-bridge-hop-audit
display_name: "网络与系统拓扑单点故障（割点/割边）、直径跳数与 N-1 连通鲁棒性静态审计器"
version: "1.0.0"
description: "Audit directed or undirected topology cuts, path budgets and single failures offline."
description_zh: "对网络或服务依赖清单进行割点、割边、跳数、时延及单故障冗余审计。"
---
# 网络与系统拓扑静态审计

适用于方案评审、网络改造前复核和服务依赖排查。仅作静态分析辅助工具，不构成最终审计结论或实际 SLA 保证。
Python 3.10+，仅标准库，离线运行。仅使用脱敏标识。

## 使用示例

在技能目录执行，输入源二选一。将下方 JSON 保存为 input.json 可复现示例。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--format json|md` 默认 md。有效输入默认返回 0，加 `--strict-exit` 时含 CRITICAL 返回 2，只有 WARN 或无告警返回 0。
参数、文件或数据无效返回 1，错误写入标准错误。演示首条命令返回 2。

```json
{
  "nodes": ["A", "B", "C"],
  "directed": false,
  "links": [
    {"id":"X","source":"A","target":"B","latency_ms":"1.25"},
    {"id":"Y","source":"B","target":"C","latency_ms":2},
    {"id":"Z","source":"A","target":"C","latency_ms":4}
  ],
  "critical_pairs": [{"source":"A","target":"C"}],
  "max_hops": 1,
  "max_ms": 4
}
```

示例无告警，跳数直径 1，最低时延直径 3.25 ms。A 到 C 直连耗时 4 ms，等于上限。6 个有序对均有双路径，评分 1。

## JSON 输入

UTF-8 对象，可带 BOM。拒绝重复键、多余字段及缺失必填项。标识符匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，区分大小写。

|字段|约束|
|---|---|
|nodes|必填，1 至 100 个唯一节点标识符的数组|
|links|必填，0 至 500 个对象，各含唯一链路 id、source、target、latency_ms，允许不同 id 的平行边|
|directed|布尔值，默认 false，true 表示从 source 指向 target|
|critical_pairs|默认空数组，最多 9900 个仅含 source、target 的对象，禁止重复，无向反序也算重复|
|max_hops|默认 6，非负整数值|
|max_ms|默认 100，单位 ms|

两端均须为已有且不同的节点。latency_ms 与两上限接受 JSON 数字或普通十进制字符串，范围 0 至 1000000000，展开后最多六位小数。
拒绝布尔数值、非有限数和负值。负零归零。所有阈值均为拟议 / PENDING_POLICY_PARAM。

## JSON 输出与判定

输出对象中所有数值为普通十进制字符串，均值和评分按 ROUND_HALF_UP 保留至多六位小数，比较使用未舍入值。

- title、policy、disclaimer 为标题、参数标签、辅助声明。directed 为布尔值，max_hops、max_ms 为生效上限。
- weak_components、strong_components 为节点数组的数组，分别按忽略方向、相互可达分组。isolated 为无任何入出边的节点数组。
- cut_nodes、bridges 为忽略方向后使分量数增加的节点及链路标识数组。Tarjan DFS 根有多个树孩子即割点，非根用子节点 low ≥ 当前发现序号，桥用严格大于。按边 ID 跳过父边。
- reachable_pairs 统计可达且起终点不同的有序对。hops 和 latency_ms 各含 diameter、average，分别对上述节点对的 BFS 最少跳数、Dijkstra 最低累计毫秒数取最大和平均。无可达对时两值均为 null。
- critical_pairs 数组每项含 source、target、hops、hop_path_ms、min_ms。最少跳路径同跳时取最低累计时延 hop_path_ms。min_ms 独立优化时延。不可达时三项数值均为 null。
- n1.strong_cut_nodes、n1.strong_bridges 为删除后强连通分量数增加的节点及链路标识数组。无向时与弱割点、割边相同。
- n1.trials 逐个删除至少有两个不同弱邻居的节点和每条链路。每项含 kind（node 或 link）、id、lost_pairs（存活节点间新增失联有序对数）、blast（单个存活源新增失联目标数的最大值）、source（达到正最大值的字典序首个源，零时 null）。单向可达性损失也计入，未必构成强割。
- n1.worst_blast 为全部试验的最大 blast，无试验取 0。n1.protected_pairs 为删除任一单边仍可达的有序对数，等价于至少两条边不相交路径。n1.redundancy_score 为该数除以 reachable_pairs，分母零时 null。
- alerts 数组每项含 level、code、target。目标为 graph、节点或链路标识、或 起点→终点。

|条件|level 与 code|
|---|---|
|强连通分量数大于 1，或存在孤点|CRITICAL DISCONNECTED、ISOLATED，分别触发|
|弱或强割点、割边|CRITICAL CUT_NODE、BRIDGE，同类同标识仅报一次|
|直径大于对应上限|WARN HOP_DIAMETER、MS_DIAMETER|
|关键对不可达|CRITICAL UNREACHABLE|
|关键对 hops 或 hop_path_ms 大于对应上限|CRITICAL PAIR_HOPS、PAIR_MS|
|小于或等于上限|对应指标不告警|

## 局限与资源索引

分裂图的有限直径只描述可达部分。评分不衡量节点独立性、共享物理风险、容量、动态路由或实际切换时间。
逐故障全源遍历适用于限定规模的静态清单。

- `engine.py` 提供 CLI、输入校验、图算法及中文报告。
- `test_engine.py` 提供标准库单元与命令行测试。
