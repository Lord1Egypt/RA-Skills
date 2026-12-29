---
name: ml-feature-psi-csi-drift
display_name: "机器学习特征库 PSI 群体稳定性指数、CSI 特征漂移与分箱缺失突变确定性审计器"
version: "1.1.1"
description: "Compare baseline and production samples using Decimal PSI, CSI, binned KS and quality signals."
description_zh: "对照基准期与生产期样本，按漂移程度排查模型评分、输入特征、缺失突变与新类别。"
---
# 机器学习特征库漂移审计

适用于模型上线监控、评分分布复核和工业传感器数据质检。仅作辅助工具，不构成最终审计结论。
所有默认和自定义策略参数均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

使用 Python 3.10+ 标准库，在技能目录执行。二选一指定 `--demo` 或 `--input`。
`--format` 可选 json（默认）或 md，`--strict-exit` 可选。
输入为 UTF-8 JSON 文件，路径 `-` 表示标准输入。帮助用 `-h` 或 `--help`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

下列 sample.json 返回 WARN，严格模式退出 0。评分 PSI 约 0.16946，KS 为 0.2，类别 CSI 为 0。

```json
{
  "policy": {"warn":"0.10","critical":"0.25","missing_pp":5,"shift_pct":20,"epsilon":"0.000001"},
  "features": [
    {"id":"score_a","kind":"score","cuts":[600],
     "expected":[550,650,550,650,550,650,550,650,550,650],
     "actual":[550,550,550,550,550,550,550,650,650,650]},
    {"id":"mode","kind":"categorical","expected":["A","B"],"actual":["B","A"]}
  ]
}
```

有效报告默认退出 0。严格模式下仅综合 CRITICAL 退出 2（演示即此情形）。
参数、读取、JSON、结构或范围错误退出 1，错误写入标准错误。

## 输入约定

- 根对象必填 features（1 至 500 项），可选 policy 对象。拒绝未知字段、重复键和重复 ID。
- 每项必填 id、kind、expected（基准）、actual（生产）。两期各为 1 至 100000 个原始观测的数组，允许不同长度。缺失仅用 null。
- id 和类别为区分大小写的字符串，1 至 64 个 Unicode 字母、数字、下划线、点或短横线。两期合并非空类别最多 1000 个。
- 输入字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后的这些字符。
- kind 为 score（数值评分，PSI）、numeric（数值特征，CSI）或 categorical（类别特征，CSI）。
- 数值类可选 cuts，1 至 100 个严格递增的有限数。按右闭区间从 0 编号，首尾向外开放，等于切点归左箱。
  缺省用基准非空样本的第 10 至 90 百分位（步长 10）去重，基准全空则只设一个非空箱。
- 样本数值、切点和策略参数的绝对值均不超过 10 的 15 次方，最多 12 位小数（含尾零）。不接受布尔值、NaN 或无穷大。
  JSON 数字允许科学计数法，如 `1e-8`，按 Decimal 应用指数后的小数位数校验。十进制字符串只允许可选负号、1 至 16 位 ASCII 整数和可选的小数部分（小数点后 1 至 12 位 ASCII 数字），拒绝 `"1e-8"`。
- 不接收预聚合频数或时间字段。调用方需事先核对时间窗口、单位和样本口径，并脱敏。

## 确定性规则与边界

policy 各键均可省略。下表均为拟议 / PENDING_POLICY_PARAM。

|键|默认值|约束与判定|
|---|---:|---|
|warn|0.10|正数。指数低于此值为 STABLE，达到此值且低于 critical 为 MODERATE_DRIFT（WARN）|
|critical|0.25|大于 warn。指数达到或超过此值为 SEVERE_DRIFT（CRITICAL）|
|epsilon|0.000001|大于 0 且小于 1，仅替换零频率|
|missing_pp|5|大于 0 且不超过 100。缺失率增幅达到此百分点数触发 MISSING_SPIKE|
|shift_pct|20|正数。均值或四分位距变动绝对百分比达到此值触发 MEAN_SHIFT 或 IQR_SHIFT|

两期共用分箱。类别按 Unicode 升序，任一期有缺失则末尾追加 null 箱。
各期按全部样本数计算占比，零占比换成 epsilon 后分别除以该期新占比之和（含两期均空的数值箱）。
令 a、e 分别为生产、基准平滑占比。PSI 和 CSI 均为各箱 `(a-e) × ln(a/e)` 之和。
计算时取两者中的较大值 h 和较小值 l，用等价式 `(h-l) × ln(h/l)` 求各箱贡献，再按贡献从小到大求和。
这样，在分箱对应关系不变时，交换两期或重命名类别不改变指数。数值类自动切点依赖基准期，换期后分箱可能改变。
KS 按原分箱顺序（箱号或类别升序，缺失箱最后）取两期原始累计占比差绝对值的最大值，先以计数交叉相乘，再除以样本数之积。
这是分箱 KS，类别排序会影响结果，不提供显著性检验。

均值与四分位距只用非空样本。所有分位数在排序后从 0 起的 `(n-1)q` 位置线性插值，IQR 为 Q75 减 Q25。
变化率为 `100 × (生产值-基准值) / |基准值|`。两值均零时记 0，零变非零时记 null 并提示 MEAN_FROM_ZERO 或 IQR_FROM_ZERO。
任一期全缺失触发 ALL_MISSING，该期统计量及变化率为 null。新增非空类别触发 UNSEEN_LEVEL。
上述质量信号至少提升到 WARN，不改变指数分级。最大贡献箱仅提示排查方向，无法证明因果或预测性能下降。

## JSON 输出

计算、策略校验和数值格式化各自使用独立的 80 位 Decimal 上下文。平滑占比、各箱贡献和指数求和临时使用 128 位有效数字，对数用 Decimal.ln()。求和后将占比、贡献和指数分别舍入到 80 位有效数字，用该精度判级、排序和选取最大贡献箱。展示值相同不一定并列。

JSON 和 Markdown 中的十进制量均按 ROUND_HALF_UP 保留至多 18 位小数，去尾零和负零，不使用科学计数法。JSON 中十进制量为字符串，计数和数值箱号为整数。JSON 保留原始标识和类别。Markdown 在汇总表、标题、最大贡献箱、新增类别和分箱表中将标识及类别里的 `_` 转义为 `\_`，避免渲染时丢失下划线。

- 根字段为 title、policy_status（拟议标记）、policy（完整参数）、disclaimer（辅助声明）、level（最高等级）、results（按 CRITICAL、WARN、OK，再按指数降序、id 升序）。
- results 每项含 id、kind、metric（PSI 或 CSI）、index、grade（指数分级）、level（含质量信号）、ks、cuts（类别为空数组）、bins。
- 每箱含 bin（箱号、类别或 null）、expected、actual（原始计数）、expected_pct、actual_pct（平滑比例，单位 1）、contribution（指数贡献）。
- 每项另含 missing_expected、missing_actual（原始缺失比例，单位 1）、missing_delta_pp（生产减基准，百分点）、unseen（新增类别数组）、signals（信号代码数组）、stats。
- stats 对类别为 null，其他含 mean、iqr 两个对象，各有 expected、actual、shift_pct（有符号百分数）。Markdown 按相同优先级展示汇总与分箱明细。

每项用 `top_bin_kind` 和 `top_bin` 标识最大贡献箱，并列时取原分箱顺序中首个（箱号或类别升序，缺失箱最后）。极小的正指数可能显示为 `"0"`，请依据 `top_bin_kind` 判断是否存在最大贡献箱。

|情形|top_bin_kind|top_bin|Markdown 最大贡献箱示例|
|---|---|---|---|
|指数恰为零|none|null|无|
|缺失箱贡献最大|missing|null|缺失箱（null）|
|非空类别贡献最大|category|类别字符串|类别「缺失箱」|
|非空数值箱贡献最大|interval|整数箱号|0|

## 资源索引

- `engine.py` 提供计算、演示和命令行报告。
- `test_engine.py` 提供边界、异常、文档示例和进程退出码测试。
