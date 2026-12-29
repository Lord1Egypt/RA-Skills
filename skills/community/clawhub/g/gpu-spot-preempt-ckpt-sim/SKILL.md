---
name: gpu-spot-preempt-ckpt-sim
display_name: "云端 GPU 训练任务 Spot 抢占式实例 vs 按需/预留成本、检查点间隔与中断损益仿真器"
version: "1.0.0"
description: "Compare distributed GPU training costs, checkpoint intervals and Spot P95 deadlines."
description_zh: "比较分布式训练四种计费方案，测算抢占返工、检查点损耗和交付风险。"
---
# GPU 训练抢占与成本仿真

适用于训练集群选型、预算复核及交付期限评估。仅作辅助工具，非最终审计或交付承诺。
全部告警规则、15% 阈值及交付期限均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 job.json 或通过标准输入传入。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input job.json --format json
python -X utf8 scripts/engine.py --input - --strict-exit
```

`--demo` 与 `--input` 必选其一，`--format` 取 md（默认）或 json，`-h/--help` 查看帮助。
输入或参数错误返回 1。成功默认返回 0，加 `--strict-exit` 时任一 CRITICAL 返回 2，仅 WARN 或无告警仍返回 0。演示严格模式返回 2。

```json
{
  "jobs": [{
    "id": "trial",
    "nodes": 2,
    "gpus_per_node": 4,
    "useful_h": 10,
    "node_mtbf_h": 20,
    "checkpoint_h": "0.125",
    "interval_h": 2,
    "restart_h": "0.5",
    "deadline_h": 15,
    "rates": {"spot": 2, "on_demand": 4, "reserved_1y": 3, "reserved_3y": "2.5"}
  }]
}
```

示例有效训练 80 GPU 时，Spot 期望耗时 12 小时，总费用 192 元，P95 为 15 小时，恰好达标且无告警。

## 输入约束

UTF-8 JSON（允许 BOM），只接受示例中的字段，全部必填，各层禁止重复键。
jobs 数组含 1 至 50 个独立方案。id 区分大小写且唯一，首位英文字母，其余仅英文字母、数字、下划线、短横线，总长 1 至 32。

|字段|单位与范围|
|---|---|
|nodes、gpus_per_node|节点数与每节点 GPU 数，JSON 整数，各 1 至 100000|
|useful_h、node_mtbf_h|无损训练时长 W、单节点平均抢占间隔 M，正小时数|
|checkpoint_h、interval_h|一次同步写入耗时 C、两次写入间有效训练时长 T，正小时数|
|restart_h、deadline_h|每次重启及重载合计 R 可为零，交付时限为正，均为小时|
|rates|spot、on_demand、reserved_1y、reserved_3y 分别为 Spot、按需、一年及三年预留摊销价，元/GPU 时，可为零|

时长与单价可用普通十进制 JSON 数或字符串，非负且至多 100000000，最多 6 位小数，字符串整数部分最多 9 位。禁止指数、布尔值及非有限值。单方案期望事件数上限 100000。

## 模型与边界

假定 N 个节点独立同分布，任一节点被抢占即全组重启。集群 MTBF 为 M/N。
Young-Daly 连续近似最优间隔为 √(2CM/N)，用于长期规划，实际测算使用输入 T。
令 K = ceil(W/T) − 1，末段 L = W − KT。完工无需再写入，T ≥ W 时全程无写入。
在有效训练时间上按泊松过程计抢占，均值 λ = WN/M。随机事件落在各段的概率与段长成正比，
条件平均回退为该段长度的一半，因此每次平均损失 A = (KT² + L²)/(2W)。

- 期望返工 λA，写入 KC，重载 λR。Spot 期望耗时 W + KC + λ(A + R)。
- 取泊松累计概率首次达到 0.95 的整数 q，Spot P95 = W + KC + q(A + R)。
  每次按固定平均损失计，忽略返工、写入和重载期间再抢占、排队及相关故障，实际长尾可能更大。
- 按需和预留基线耗时 W，假设无需防抢占写入。各方案总费用为期望耗时乘 GPU 总数乘单价，
  每有效 GPU 时成本为总费用除以有效 GPU 时。预留利用率与承诺期闲置成本应预先摊入报价。

|判据|小于|等于|大于|
|---|---|---|---|
|100(KC + λA)/W 与 15 比较|通过|通过|WARN INTERVAL_WASTE|
|Spot 期望总费用与按需比较|通过|通过|CRITICAL SPOT_PREMIUM|
|Spot P95 与 deadline_h 比较|达标|达标|CRITICAL DEADLINE_MISS|

间隔损耗按有效 GPU 时计，不含重载。规则可同时触发。计算使用 80 位 Decimal，判定先于展示舍入。

## JSON 输出

顶层含 policy、waste_limit_pct、disclaimer、jobs。所有数值输出为普通十进制字符串，
按 ROUND_HALF_UP 保留至多 12 位小数并去尾零。jobs 按输入顺序返回以下字段。

|字段|含义|
|---|---|
|id、gpu_count、useful_gpu_h|方案标识、GPU 总数、有效 GPU 时|
|cluster_mtbf_h、optimal_interval_h、interval_h|集群 MTBF、理论最优和实际间隔（小时）|
|checkpoints、checkpoint_io_h、expected_events|写入次数、写入小时、期望抢占次数|
|rework_h、reload_h、waste_pct|期望返工小时、期望重载小时、间隔损耗百分数|
|p95_events、p95_wall_h、deadline_h、meets_deadline|P95 次数、P95 小时、期限小时、是否达标（布尔）|
|costs|与 rates 同名的四个方案对象，各含 rate（单价）、wall_h（期望小时）、total（总元）、effective_rate（元/有效 GPU 时）|
|alerts|数组，元素含 level、code（见边界表）及 message（中文提示），无风险为空数组|

## 资源索引

- `engine.py` 提供命令行、内置演示和两种报告。
- `test_engine.py` 覆盖公式、边界、示例及命令行退出码。
