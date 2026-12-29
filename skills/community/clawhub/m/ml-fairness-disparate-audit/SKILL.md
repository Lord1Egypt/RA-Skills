---
name: ml-fairness-disparate-audit
display_name: "AI/风控模型算法公平性（人口统计学均等、均等赔率与 80% 不利影响红线）确定性审计器"
version: "1.0.0"
description: "Audit binary score thresholds, group fairness and accuracy using exact decimal comparisons."
description_zh: "比较全局与分组评分阈值，审计混淆矩阵、选中率、均等赔率和不利影响。"
---
# AI/风控模型算法公平性审计

适用于信贷、招聘、保险、招生等二分类模型的离线分组复核。仅供 AI 治理辅助审计，非最终审计结论，不构成法律认定。
所有评分阈值和红线均为**拟议 / PENDING_POLICY_PARAM**。分组模拟仅供评估，不能直接作为部署或个体决策依据。

## 使用示例

在技能目录使用 Python 3.10+，仅需标准库。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。可选 `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
正常返回 0。加 `--strict-exit` 后任一方案有 CRITICAL 返回 2，仅 WARNING 仍返回 0。输入或参数错误返回 1，错误写入标准错误。

下面的 sample.json 与内置演示等效。

```json
{
  "reference_group": "A",
  "global_threshold": 0.5,
  "group_thresholds": {"B": "0.4"},
  "records": [
    {"id":"A1","group":"A","score":"0.9","label":1,"count":4},
    {"id":"A2","group":"A","score":"0.2","label":0,"count":6},
    {"id":"B1","group":"B","score":"0.8","label":1,"count":2},
    {"id":"B2","group":"B","score":"0.4","label":1,"count":2},
    {"id":"B3","group":"B","score":"0.1","label":0,"count":6}
  ]
}
```

全局方案 DIR 为 0.5，均等赔率差为 0.5，触发两项 CRITICAL。模拟后 DIR 为 1，均等赔率差为 0，准确率从 0.9 升至 1。严格模式仍返回 2。

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝未知字段、重复键和空文件。
数值可用 JSON 数字或同格式字符串，普通十进制整数部分最多 18 位，小数部分最多 12 位，禁止前导零、正号、科学计数、非有限数和布尔值。负零归零。

`records[].id`、`records[].group`、`reference_group` 和 `group_thresholds` 的键均须为脱敏字符串，长度 1 至 80 个 Unicode 码点。按原文区分大小写，不做归一化。禁止以下字符或写法：

- 首尾空白、控制符（Cc，含 C0、DEL、C1）、格式符（Cf，含零宽空格 U+200B）、孤立代理码（Cs）及行段分隔符（Zl、Zp）。类别以运行时 Python 的 Unicode 数据库为准。
- 另禁用以下默认可忽略码位（十六进制，含两端），涵盖变体选择符和填充符等：`034F`、`115F–1160`、`17B4–17B5`、`180B–180F`、`2065`、`3164`、`FE00–FE0F`、`FFA0`、`FFF0–FFF8`、`E0000–E0FFF`。

例如，ID `B\u200b0` 或群体名 `A\u200b` 会使整份输入返回 1，无报告输出。引擎不删除字符或合并记录，也不识别所有外观相似的字符。

|字段|类型和规则|
|---|---|
|records|必填对象数组，1 至 1000000 行，至少两个群体|
|records[].id|必填字符串，全局唯一的行标识|
|records[].group|必填字符串，群体标识|
|records[].label|必填，真实标签 0 或 1，1 表示有利结果|
|records[].score|必填，正类概率 [0,1]，硬分类可用 0 或 1|
|records[].count|可选，完全相同样本的正整数频数，默认 1|
|global_threshold|可选，[0,1]，默认 0.5|
|group_thresholds|可选对象，已知群体到 [0,1] 阈值的映射，未列出者沿用全局值，默认空对象|
|reference_group|可选，已知群体字符串。默认选全局方案选中率最高组，并列取 Unicode 码点顺序首组。模拟固定同一参照组|

## 规则与边界

按 count 累计。TP、FP、TN、FN 分别为真正、假正、真负、假负，N 为组内频数之和。

|判定项|小于|等于|大于|
|---|---|---|---|
|score 对当前阈值|预测 0|预测 1|预测 1|
|DIR 对 0.80|CRITICAL LOW_DIR|通过|通过|
|均等赔率差对 0.10|通过|通过|CRITICAL HIGH_ODDS_DIFF|

- selection_rate = (TP+FP)/N。tpr = TP/(TP+FN)，用于机会均等。fpr = FP/(FP+TN)。precision = TP/(TP+FP)，用于比较预测均等性。
- calibration_gap 为组内平均评分与实际正例率之差的绝对值。它不衡量分箱校准，硬分类输入时仅表示预测与实际正例率的偏差。
- accuracy = 所有组正确数之和 / 总频数。dir = 全组最低选中率 / 参照组选中率（含参照组）。指定低选中率参照组可能降低检出能力。
- demographic_parity_diff 为选中率极差。equalized_odds_diff 为 TPR 极差与 FPR 极差中的较大值。极差取最大减最小。
- 分母为零时对应值为 null，提示 WARNING，代码为 UNDEFINED_TPR、UNDEFINED_FPR、UNDEFINED_PRECISION 或 UNDEFINED_DIR。
  任一组缺 TPR 或 FPR 时完整均等赔率差为 null，提示 INCOMPLETE_ODDS。各指标在至少两组有值时仍独立检查可观测极差，超限仍报 CRITICAL。
- Decimal 交叉相乘判定，差值在舍入前计算。展示按 ROUND_HALF_UP 保留最多 12 位小数，去尾零。临界显示值可能与红线相同，以告警为准。
- 不估计因果关系、抽样误差或统计显著性，需另行核查标签质量、样本代表性与适用政策。

## 输出结构

JSON 中计数为整数，其他数值为十进制字符串。不可算指标及相关差值为 null，Markdown 标为“不可算”。

|层次|字段|
|---|---|
|根对象|policy、disclaimer、dir_min、odds_max、global_threshold、baseline（全局）、simulated（分组）、delta（模拟减全局）|
|baseline 和 simulated|reference_group、groups、alerts，以及下列四个指标|
|delta 及两个方案共用指标|accuracy、dir、demographic_parity_diff、equalized_odds_diff|
|groups[群体标识]|threshold、count、tp、fp、tn、fn、selection_rate、tpr、fpr、precision、calibration_gap|
|alerts[]|level（WARNING 或 CRITICAL）、code、message、group（群体标识，跨组提示为 null）|

## 资源索引

- `engine.py` 提供命令行、指标计算及中文报告。
- `test_engine.py` 提供单元测试及 CLI 回归验证。
