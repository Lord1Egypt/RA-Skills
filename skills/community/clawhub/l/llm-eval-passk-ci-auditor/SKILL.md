---
name: llm-eval-passk-ci-auditor
display_name: "大模型评测集基准污染（N-gram 重叠）检测、无偏 pass@k 与置信区间精确核算器"
version: "1.0.0"
description: "Audit benchmark overlap, unbiased pass@k, paired scores and accuracy claims offline."
description_zh: "离线复核代码或推理评测的语料重叠、采样通过率与两模型配对差异。"
---
# 大模型评测集基准污染（N-gram 重叠）检测、无偏 pass@k 与置信区间精确核算器

适用于评测集入库、代码采样结果核对和同题榜单复审。仅作辅助核算，不构成最终审计结论。
重叠不证明训练泄漏，统计显著不证明因果。所有阈值及告警规则均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录运行，Python 3.10+，仅用标准库。将下方输入保存为 sample.json。

~~~bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input sample.json --format json --strict-exit
~~~

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
输入或参数错误返回 1。正常输出返回 0，加 `--strict-exit` 后出现 CRITICAL 返回 2，仅 WARNING 仍返回 0。
演示为合成数据，严格模式返回 2。下例返回 0，通过率均值 0.7，B−A 分差 0.1，有小样本提示。

~~~json
{
  "k": 2,
  "mode": "word",
  "gram": 2,
  "threshold": 0.05,
  "seed": 42,
  "rounds": 2000,
  "claim_b_accuracy_gain": false,
  "corpus": ["取出 最大 元素"],
  "tasks": [
    {"id":"T1","prompt":"计算 序列 长度","n":5,"c":2,"a":0,"b":1,"score_a":"0.6","score_b":"0.7"},
    {"id":"T2","prompt":"推导 集合 交集","n":5,"c":2,"a":1,"b":1,"score_a":"0.8","score_b":"0.9"}
  ]
}
~~~

## JSON 输入

UTF-8，可带 BOM。拒绝重复键、未知字段、非有限数和指数记法。整数须为 JSON 整数，布尔值不能作数值。
比例和分数可用普通十进制数或同形字符串，整数部分为 0 或 1，最多 12 位小数，负零归零。

|顶层字段|约束|
|---|---|
|k|必填，整数 1–10000|
|tasks|必填，1–5000 个同题配对对象，按输入顺序抽样|
|corpus|必填，1–5000 条训练或参考文本字符串|
|mode / gram|可选，char 或 word，默认 char。窗口整数 1–64，默认 8|
|threshold|可选，重叠比例 (0,1]，默认 0.05|
|seed / rounds|可选，整数种子 0–999999999，默认 42。整数轮数 100–10000，默认 2000。轮数乘题数 ≤ 10000000|
|claim_b_accuracy_gain|可选，布尔值，默认 false。true 表示声明 B 正确率显著高于 A|

每题必填 id、prompt、n、c、a、b。id 为唯一且区分大小写的脱敏标识，匹配
`[A-Za-z][A-Za-z0-9_-]{0,39}`。prompt 与每条语料均须非空白，单条最多 20000 字符，
规范化后合计最多 500000 字符。n 为采样数 1–10000，c 为成功数 0–n，均为整数。
a、b 分别是 A、B 的单次正确性整数 0 或 1，与采样统计独立。
可选 score_a、score_b 为 [0,1] 分数，所有题统一成对提供或全部省略，省略时采用 a、b。

## 规则与边界

- 每题用精确整数组合数计算 [C(n,k)−C(n−c,k)] / C(n,k)，不足 k 的失败样本对应组合数为 0。
  仅对可估计题等权平均。无偏性依赖同题独立同分布采样。污染提示不自动剔除题目。
- 对全文依次做 NFKC、casefold、空白折叠与首尾去空白，以 SHA-256 比对规范化全文。
  char 按 Unicode 码点含空格，word 按空格切分，保留标点。窗口不跨语料条目。
  重叠率为题面不同窗口中出现在语料窗口并集的比例，按命中数与阈值乘分母直接比较。
- 两模型正确率用 Wilson 双侧 95% 区间，z = 1.959963984540054。
  Bootstrap 用局部 Random(seed) 按题索引 randrange 有放回等量重采样 B−A，
  对均值取 2.5% 和 97.5% 分位，按 (轮数−1)×分位线性插值。同版本、同顺序可复现。
- McNemar 双侧 5% 检验仅用正确性。令 u、v 为仅 A、仅 B 正确数，
  χ² = max(0, |u−v|−1)² / (u+v)，无不一致对时记 0。采用连续性校正与一自由度近似。
  小样本、相关题目、重复试验或多榜比较需另行复核，分数区间与正确率结论可不同。

|条件|结果|
|---|---|
|n < k / n = k / n > k|WARNING N_LT_K 且通过率为 null / 有成功即 1 否则 0 / 按公式|
|全文哈希相同|CRITICAL EXACT_DUPLICATE，优先于其他重叠提示|
|非重复且无窗口|WARNING SHORT_PROMPT，重叠率 null|
|非重复且重叠率 < / = / > threshold|无提示 / CRITICAL OVERLAP / CRITICAL OVERLAP|
|u+v < 25 / ≥ 25|WARNING SPARSE_DISCORDANCE / 无此提示|
|χ² ≤ chi2_cutoff（约 3.841459） / 大于临界值|未显著 / 显著，且 v > u 才支持 B 提升|
|声明提升但未获支持|CRITICAL UNSUPPORTED_GAIN|

## JSON 输出

计数和种子为整数，判断值为布尔值。Decimal 工作精度 60，结果用 ROUND_HALF_UP 保留至多 12 位小数，
输出普通十进制字符串，临界值原样保留。判断使用展示舍入前的值。区间均为 [下限,上限]。

- title、policy、disclaimer 为标题、拟议标记和辅助工具声明。
- config 含 k、mode、gram、threshold、seed、rounds、claim_b_accuracy_gain 的实际值及 chi2_cutoff、sparse_below。
- tasks 数组逐题含 id、n、c、pass_at_k、matched（命中数）、grams（不同窗口数）、overlap、duplicate（全文重复）。
- eligible 为有效题数，mean_pass_at_k 为均值，无有效题时为 null。
- comparison 含 count（全部题数）、model_a、model_b（各含 correct、accuracy、wilson95），
  score_source（scores 或 binary）、mean_delta、bootstrap95、positive_ci（下限严格大于零）及
  mcnemar（a_only、b_only、chi2、significant、b_gain）。
- alerts 数组逐项含 level、code（见边界表）、id（整体提示为 null）。无提示时为空数组。

## 资源索引

- `engine.py` 离线 CLI、内置演示与中文 Markdown 报告。
- `test_engine.py` 边界、输入、文档示例与进程退出码回归测试。
- `SKILL.md` 参数、算法与适用范围。
