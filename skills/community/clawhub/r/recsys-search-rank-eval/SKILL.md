---
name: recsys-search-rank-eval
display_name: "搜索排序与推荐系统离线指标评测器（MAP / NDCG / 多样性 / 覆盖率 / 头部马太基尼系数）"
version: "1.0.0"
description: "Evaluate graded rankings, diversity, catalog reach and exposure concentration offline."
description_zh: "对搜索或推荐列表做离线质量评测，排查头部集中、新品曝光不足和目录饥饿。"
---
# 搜索排序与推荐系统离线指标评测器

适用于离线回放、排序版本对比和推荐曝光排查。仅供离线辅助分析，不构成最终审计结论。
所有默认及自定义告警阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录使用 Python 3.10+，无需安装依赖。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
输入或参数错误返回 1，错误写入标准错误。有效报告默认返回 0。
启用 `--strict-exit` 时含 CRITICAL 返回 2，只有 WARN 或无告警返回 0。
演示同时触发基尼严重告警和覆盖率预警。

将以下 UTF-8 JSON 保存为 sample.json。该例无告警，MAP@K 为 0.500000，
NDCG@K 为 0.630930，MRR 为 0.500000，Recall@K 为 1.000000，
ILD 为 0.666667，目录覆盖率为 100%，新品曝光和头部曝光各为 50%，基尼为 0。

```json
{
  "k": 2,
  "catalog": [
    {"id":"A","attributes":["共同","甲类"],"is_new":false},
    {"id":"B","attributes":["共同","乙类"],"is_new":true}
  ],
  "queries": [
    {"id":"Q","ranking":["A","B"],"labels":{"A":0,"B":3}}
  ],
  "thresholds":{"gini_warn":0.4,"gini_critical":0.6,"coverage_min_pct":20}
}
```

## 输入约定

- 输入为 UTF-8 JSON（可带 BOM），顶层为对象，必填 k、catalog、queries。各层拒绝重复键和未知字段。
- 所有数字均拒绝科学计数法（含 e 或 E）、非有限值和布尔值。整数位数受 Python 运行时的十进制整数转换限制。
  可用 `sys.get_int_max_str_digits()` 查看当前上限。若返回 0 或运行时不提供此限制，工具不另设位数上限。
  例如 Python 3.11 默认上限为 4300 位。此时 k 为 10 的 10 次方或 10 的 4299 次方均可用，
  10 的 4300 次方有 4301 位，解析失败并返回 1。
- k 为正整数，可大于实际列表长度。k 和等级只接受 JSON 整数。
- catalog 为非空全量目录数组。每项必填 id、非空且无重复的属性标识数组 attributes、布尔型新品标记 is_new。
- queries 为非空数组。每项必填 id、按名次升序排列的物品 ID 数组 ranking 和物品 ID 到整数等级 0..3 的对象 labels。
  两者允许为空，均只能引用目录内物品。单榜不可重复，跨榜允许重复。遗漏等级视为 0，榜外标签参与理想排序及召回分母。
- 标识均为首尾无空白的非空可打印字符串，区分大小写。按 Python `str.isprintable()` 判断，
  包括经 JSON 转义后解码出的 C0、DEL、C1 在内的不可打印字符均拒绝。目录 ID 和查询 ID 各自唯一。
- thresholds 为可选对象，各字段可独立省略，默认值见示例。接受 JSON 整数或普通十进制小数，小数部分最多六位（含末尾的零）。
  0 ≤ gini_warn < gini_critical ≤ 1，0 ≤ coverage_min_pct ≤ 100。

## 输出与计算规则

JSON 顶层包含 policy（上述拟议标记）、disclaimer（辅助声明）、thresholds（补全的三个阈值）、
metrics、alerts，以及整数 k、query_count（查询数）、catalog_size（目录数）、impressions（曝光次数）、
unique_items（曝光物品数）、top_item_count（头部物品数）。阈值及指标均为固定六位小数字符串。
展示使用 Decimal 按 ROUND_HALF_UP 舍入，负零归零。Markdown 呈现相同摘要。

前五项按查询等权平均，含空榜。MAP、MRR、Recall、ILD 使用整数计数和精确分数汇总。
NDCG 的折扣、增益求和与单查询得分使用 60 位有效数字的 Decimal，再将各查询得分精确汇总。
均值截断到小数第七位供六位舍入，查询顺序不影响结果。例如 (1 + 3/12) / 32 = 0.0390625，显示为 0.039063。
曝光指标使用 60 位有效数字的 Decimal。等级大于 0 为相关，R 为全部相关数。除 MRR 外只统计前 K 位，短榜不补位。

|metrics 字段|定义|
|---|---|
|map_at_k|前 K 位各相关名次的累计精确率之和除以 min(R,K)|
|ndcg_at_k|增益 2^等级 − 1 乘 ln(2)/ln(名次+1) 后求和，再除以全部标签降序取前 K 位的理想得分|
|mrr|完整榜单首个相关名次的倒数，未命中为 0|
|recall_at_k|命中相关数除以 R|
|ild|所有无序物品对的属性集合对称差大小除以并集大小，再取均值，少于两项为 0|
|coverage_pct|曝光物品数占全目录百分比|
|new_exposure_pct|新品曝光次数占全部曝光百分比|
|gini|曝光物品按次数 x 升序排列，n 为曝光物品数，求和 (2i−n−1)×xᵢ 后除以 n×总曝光，i 从 1 起|
|top_1_pct_share|曝光次数最高的 ceil(n/100) 个物品占总曝光百分比，并列只取规定数量|

百分比单位为 0..100，其余为 0..1。分母为零时记 0。每次出现计一次曝光，不做位置加权。
alerts 为对象数组，每项含 level、code 和中文 message，无告警为空数组。告警按未舍入值判断，可并存。

|条件|level|code|
|---|---|---|
|基尼 ≤ gini_warn|无|无|
|gini_warn < 基尼 ≤ gini_critical|WARN|GINI_HIGH|
|基尼 > gini_critical|CRITICAL|GINI_HIGH|
|有曝光且覆盖率 < coverage_min_pct|WARN|CATALOG_STARVATION|
|覆盖率等于或高于下限且有曝光|无目录告警|无|
|总曝光为 0，即使下限为 0|CRITICAL|CATALOG_STARVATION|

新品由输入标记，不推断时间。仅曝光一种物品时基尼为 0，须结合头部份额和覆盖率解读。
离线指标不能证明线上效果或信息茧房因果关系。列表内两两比较的时间成本随截断长度平方增长。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示及报告。
- `test_engine.py` 在同一进程内测试指标、输入和退出码，不创建临时文件或启动子进程。
