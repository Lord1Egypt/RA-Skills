---
name: k8s-finops-binpack-rightsize
display_name: "Kubernetes FinOps 容器资源降配（Requests vs P95）与节点装箱（Bin-Packing）浪费审计器"
version: "1.0.0"
description: "Audit Pod requests, monthly costs and two-dimensional first-fit decreasing packing offline."
description_zh: "对同规格节点池进行请求降配、资源不足、节点失衡和成本归属测算。"
---
# Kubernetes FinOps 资源审计

适用于容量复盘、成本分摊和缩容前试算。仅为辅助工具，非最终审计结论。
全部策略均为拟议 / PENDING_POLICY_PARAM。输入应脱敏，使用同一观测窗口的快照。

## 使用示例

在技能目录运行，Python 3.10+，无需安装依赖。将下方 JSON 保存到自选路径 snapshot.json。

```sh
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一，PATH 为 UTF-8 JSON 文件，`-` 读取标准输入。
`--format` 可选 json（默认）或 md。`--strict-exit` 使任一 CRITICAL 返回 2；
正常、仅 WARN 或关闭严格模式时有效报告返回 0。参数或输入错误返回 1，错误写入 stderr。
演示含严重风险，首条命令返回 2。

```json
{
  "capacity": {"cpu": 4, "memory": 8},
  "rates": {"cpu": 10, "memory": 2},
  "nodes": ["n-a", "n-b"],
  "percentile": "p95",
  "headroom_pct": 20,
  "imbalance_pct": 40,
  "workloads": [
    {"id": "api", "node": "n-a", "namespace": "apps", "team": "blue",
     "request": {"cpu": 2, "memory": 4},
     "p95": {"cpu": 1, "memory": 2}, "p99": {"cpu": 2, "memory": 3}}
  ]
}
```

此例仅 WARN，严格模式返回 0。请求余量估值每月 11.2 美元，目标装箱可减 1 个节点，
每月节省 56 美元，收益率 50%。

## 输入约定

仅接受列出的字段，拒绝重复键。资源对均为含 cpu（vCPU）、memory（GiB）的对象。
数值可为普通十进制数或数字字符串，0 至 1000000，整数部分最多 7 位，小数最多 6 位，
拒绝指数、布尔与非有限值。标识匹配 `[a-z][a-z0-9-]{0,62}`。

|根字段|含义|
|---|---|
|capacity|每个节点相同的可调度容量，资源对，两项正数|
|rates|每 vCPU 和每 GiB 的美元月单价，资源对，两项正数|
|nodes|1 至 1000 个唯一节点标识，含空节点|
|workloads|1 至 5000 条记录，每条为一个独立 Pod，副本须展开|
|percentile|可选 p95（默认）或 p99|
|headroom_pct|可选，默认 20，范围 [0,100]，单位 %|
|imbalance_pct|可选，默认 40，范围 (0,100]，单位百分点|

每条记录必填全局唯一 id、已列出的 node、namespace、team 四个标识及三个资源对
request、p95、p99。请求均须为正，节点请求总量不得超容量。观测逐维满足 0 ≤ p95 ≤ p99 ≤ capacity。
仅所选分位参与分类。无时间序列、单位后缀或隐式单位换算。

## 判定边界与核算

逐维目标 = 所选分位 × (1 + headroom_pct / 100)，可回收 = max(请求 − 目标, 0)。

|条件|结果|
|---|---|
|任一请求 < 目标|UNDER_REQUESTED，CRITICAL，优先于另一维余量|
|两维请求 = 各自目标|RIGHT_SIZED，无预警|
|两维均 ≥ 目标且至少一维 > 目标|OVER_REQUESTED，WARN|
|节点两维请求分配率绝对差 < imbalance_pct|无失衡预警|
|差值 ≥ imbalance_pct|IMBALANCE，WARN，低分配率维度全部剩余量列为潜在搁置|

成本为资源量与对应单价乘积之和，按整月美元计。总成本 = 节点数 × 单节点容量成本；
空闲 = 总成本 − 请求成本。余量估值为可回收资源成本，未抵扣不足维度的补配。
空闲按各组请求成本占比分摊，按标识升序累计舍入至 12 位后取差，末组结清。
命名空间和团队是同一笔成本的两种视图。各项均用 Decimal，ROUND_HALF_UP，百分比展示至多 6 位，
不以展示值判定。金额保留精确小数。

当前和目标分别按请求及目标资源做 FFD。按两维容量占比的最大值降序，
再按 CPU、内存降序、id 升序。依次放入首个两维都能容纳的箱，允许恰好填满，否则开新箱。
可减节点数 = max(现有数 − 箱数, 0)。月省 = 可减数 × 单节点成本。
优化收益率 = 目标月省 / 总成本 × 100%。两轮月省互斥，均不可再加空闲或余量估值。

## JSON 输出

根对象如下。资源、金额、百分比为无指数十进制字符串，节点计数为整数。资源对沿用输入结构。

- disclaimer 为辅助声明，policy 含 tag、percentile、headroom_pct、imbalance_pct。capacity、rates 回显资源对。
- workloads 数组保留输入记录字段，新增 target、reclaim 资源对，status 分类，
  risk_dimensions 不足维度数组（cpu、memory），requested_usd 请求成本、slack_usd 余量估值。
- nodes 数组每项含 id、allocated 请求合计资源对、cpu_pct、memory_pct 分配率、
  stranded 潜在搁置资源对及 idle_usd 空闲成本。
- alerts 数组每项含 level（WARN 或 CRITICAL）、code（上述异常分类、IMBALANCE 或目标装箱异常状态）、
  subject（Pod 或节点标识，目标装箱异常为 cluster）。
- current_ffd、target_ffd 各含 status、bins（按开箱顺序的 Pod 标识二维数组）、
  required_nodes、reducible_nodes、savings_usd。FIT 表示可容纳，EXTRA_BINS 表示箱数超过现有数
  （目标轮 WARN）。OVERSIZED 表示单项目标超单节点（CRITICAL），此时 bins 为空，
  required_nodes 为 null，可减数、月省及收益率为零。
- summary 含 total_usd、requested_usd、idle_usd、slack_usd、reclaim 资源对、optimization_yield_pct。
- by_namespace、by_team 数组每项分别以 namespace、team 标识，另含 requested_usd、slack_usd、idle_share_usd。

## 限制

FFD 仅给出该算法的模拟结果，不能证明全局最优或集群一定缺容。忽略亲和性、污点、可用区、
迁移开销、系统预留以外的额外开销及价格折扣。快照无法证明永久搁置。
零观测可产生零目标，上线前须核实采样覆盖和最低请求。请求不足提示潜在限流或 OOM 风险，
不证明实际发生。工具不读取集群、不修改配置。

## 资源索引

- `engine.py` 离线 CLI、内置演示与中文报告。
- `test_engine.py` 标准库 unittest 回归测试。
- `SKILL.md` 本说明及输入样例。
