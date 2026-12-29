---
name: hybrid-rrf-latency-pareto
display_name: "混合检索（BM25 + 稠密向量）RRF 融合权重网格寻优与延迟-召回帕累托前沿评测器"
version: "1.0.0"
description: "Offline Decimal grid search with paired recall tests and a latency–recall Pareto frontier."
description_zh: "对脱敏查询的双路排名做离线融合，核验召回增益与 P95 超限风险。"
---
# 使用示例

适用于已有标注、排名和同批延迟样本的检索调参。仅作离线评测辅助工具，不构成最终审计或上线结论。
Python 3.10+，仅用标准库，在本目录执行。演示为合成数据，严格模式预期返回 2，普通模式返回 0。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

将以下内容作为 UTF-8 的 sample.json。预期返回 0，rrf/20/0.5 与 linear/0.5 的 Recall@1 均为 1，P95 均为 50 ms。单条查询不足以证明显著增益。

```json
{
  "top_k": 1, "sla_ms": 50, "significance": "0.05",
  "rrf_k": [20], "dense_weights": ["0.5"], "alphas": [0, "0.5", 1],
  "queries": [{
    "id": "Q1", "relevant": ["R"],
    "sparse": [{"id":"A","score":10},{"id":"R","score":9},{"id":"B","score":1}],
    "dense": [{"id":"C","score":10},{"id":"R","score":9},{"id":"D","score":1}],
    "sparse_ms": 15, "dense_ms": 40, "hybrid_ms": 45, "rerank_ms": 5
  }]
}
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
输入或参数错误返回 1，错误信息写入标准错误。有效报告写入标准输出，默认返回 0，指定 `--strict-exit` 时任一 CRITICAL 返回 2。

## 输入约定

拒绝未知键、重复键、布尔数值和非有限数。普通数值可用 JSON 整数、定点小数或十进制定点字符串，范围 0 至 1000000000，最多九位小数（含末尾零）。字符串格式为 `-?[0-9]{1,10}(?:[.][0-9]{1,9})?`，负零按零处理。JSON 数字和数值字符串均拒绝科学计数法。整数参数仅收 JSON 整数。
所有 ID 为 1 至 64 位 ASCII 字母、数字、下划线或短横线，区分大小写。键名和字符串值均不接受 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后也不接受。

|根字段|约束和默认值|
|---|---|
|top_k|必填，评测截断 K，整数 1 至 10000|
|sla_ms|必填，拟议 / PENDING_POLICY_PARAM，毫秒上限|
|queries|必填，1 至 1000 个查询对象|
|rrf_k|可选，整数数组，每项 1 至 10000，默认 [20,40,60,100]|
|dense_weights|可选，数值数组，每项在开区间 (0,1)，默认 [0.5]|
|alphas|可选，数值数组，每项在闭区间 [0,1]，默认 0 至 1 步长 0.1|
|significance|可选，拟议 / PENDING_POLICY_PARAM，开区间 (0,1)，默认 0.05|

三个网格分别接受 1 至 20 个互异值，按升序评测。查询对象字段如下。

- id 为唯一查询 ID。relevant 为 1 至 1000 个互异相关文档 ID，允许未召回的文档。其余文档按不相关处理。
- sparse、dense 各含 1 至 1000 个 {id, score} 对象。各路内 ID 唯一，跨路同 ID 表示同一文档。非负分数降序，同分保留输入名次。
- sparse_ms、dense_ms、hybrid_ms 必填，分别为本次单路和双路检索耗时。双路耗时含融合，由所有内部权重点共享。可选 rerank_ms 默认 0，逐查询加到各路径，仅模拟耗时，不改变排名。

## 计算与边界

|条件|处理|
|---|---|
|RRF|rrf/k/w 遍历 k 与稠密权重 w 的笛卡尔积。得分 (1−w)/(k+稀疏名次) + w/(k+稠密名次)，名次从 1 开始，缺失项为 0|
|0 < a < 1|linear/a 按查询分路做 (分数−最小值)/(最大值−最小值)，常量路命中记 1，缺失记 0。得分 a×稠密 + (1−a)×稀疏|
|a = 0 或 1|直接使用 sparse 或 dense 原排名和单路延迟|
|融合分数相同|双路并集按文档 ID 字典序升序破同分|
|P95 < 或 = 上限|OK。取总耗时升序第 ceil(0.95×查询数) 项|
|P95 > 上限|CRITICAL，仍参与前沿计算|
|支配|召回不低且延迟不高，至少一项严格更优。相同坐标全部保留|

三个检索指标按查询宏平均。Recall@K 为前 K 命中数除以全部相关数。MRR 使用完整返回列表首个命中的倒数，未命中为 0。
Recall@K 和 MRR 分别按相关数和首命中名次的最小公倍数通分，精确累加后再按全部查询数取平均。召回差在通分后直接相减，查询顺序不影响这三项结果。
NDCG@K 为二元相关增益按 1/log2(名次+1) 折扣求和后除以理想值，理想值按全部相关数与 K 的较小值计算，折扣及均值使用 80 位有效数字的 Decimal 近似计算。

每个双路配置分别对两条基线按查询比较 Recall@K，剔除平局后做单侧精确符号检验。原始 p 为公平二项分布中胜数至少达到观察值的概率，全平取 1。
Bonferroni 校正为 min(1, p×比较总数)。两组校正 p 均 ≤ significance 且两组宏召回差均严格为正才判显著胜出。
检验针对非平局胜率，不能证明总体均值必然提高。需独立代表性查询，重复样本会夸大证据。建议用独立留出集复核。演示重复模式仅验证程序分支。

## JSON 输出

- 根对象 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助声明）、top_k、query_count、comparisons（整数，比较数为双路配置数的两倍）、sla_ms、significance、configs、frontier。
- configs 依次列出 sparse、dense、rrf/k/w 和 linear/a。每项含 id、recall、mrr、ndcg、p95_ms、status（OK 或 CRITICAL）、tests、beats_both。
- 双路 tests 以 sparse、dense 为键，各含 wins、losses、ties（整数）、adjusted_p、delta_recall（相对基线的宏召回差）。beats_both 为布尔值。单路及端点 tests 为空对象，beats_both 为 null。
- frontier 为所有非支配配置 ID 数组。可按 status 筛选合规项，MRR 与 NDCG 仅作补充指标。
- 除整数计数和 K 外，数值均输出定点字符串，去掉小数末尾的零。延迟单位为 ms。JSON 和 Markdown 使用相同的数值精度。
- 仅 recall、mrr、ndcg 和 delta_recall 按 ROUND_HALF_UP 舍入到最多 12 位小数，恰在中点时向远离零的方向舍入。前沿和增益判断使用舍入前的召回。
- adjusted_p 完整输出精确的有限小数，不受 12 位限制。非平局数为 n 时，二项概率的分母为 2 的 n 次方，校正后最多 n 位小数。例如 20 胜、0 负、4 次比较时，校正值为 4 / 2²⁰。

## 资源索引

- `engine.py` 离线 CLI 和合成演示。
- `test_engine.py` 标准库回归测试，含本页示例。
