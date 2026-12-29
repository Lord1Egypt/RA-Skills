---
name: ai-dataset-annot-iaa-calc
display_name: "AI 训练与标注数据集质控（Cohen's Kappa / Fleiss' Kappa 一致性、类别失衡与数据泄漏核验器）"
version: "1.0.0"
description: "Offline single-label dataset audit for rater agreement, split leakage, class imbalance and reference accuracy."
description_zh: "离线核验训练与微调数据的标注一致性、跨分区泄漏、类别分布和标注员偏差。"
---
# AI 训练与标注数据集质控

适用于单标签分类语料交付、微调前分区复核与标注抽检。仅供辅助核验，不构成最终审计或验收结论。全部默认及自定义阈值均为 **拟议 / PENDING_POLICY_PARAM**。

## 调用

从仓库根目录运行，使用 Python 3.10+ 标准库。

```sh
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input data.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。成功默认退出 0。加 `--strict-exit` 时存在 CRITICAL 退出 2（包括演示），仅 WARNING 或无告警退出 0。参数或输入错误写 stderr 并退出 1。

## 输入 data.json

```json
{
  "labels": ["甲", "乙"],
  "annotators": ["A", "B"],
  "thresholds": {"imbalance_cap": "5", "min_accuracy": "0.8"},
  "samples": [
    {"id":"S1","split":"train","text":"文本一","label":"甲","annotations":{"A":"甲","B":"甲"}},
    {"id":"S2","split":"val","text":"文本二","label":"乙","annotations":{"A":"乙","B":"乙"}}
  ]
}
```

UTF-8 对象，允许 BOM。拒绝重复键和未声明字段。标识均为非空可打印字符串，两端不得留白，精确区分大小写。

|字段|类型与约束|
|---|---|
|labels|必填，至少一个唯一类别标识组成的数组，包含预期零频类别|
|annotators|必填，至少两个互异标注员标识组成的数组，全批次共用|
|samples|必填，非空对象数组，可只含一个分区|
|samples[].id|必填，分区内唯一标识，重复为输入错误|
|samples[].split|必填，train、val、test 三选一|
|samples[].text|必填，规范化后非空的字符串|
|samples[].label|最终参考类别标识，可缺失|
|samples[].annotations|可选对象，键为已登记标注员，值为类别标识，省略等同空对象|
|thresholds|可选对象，两个字段均可省略，普通十进制数或对应字符串，最多六位小数，遵循 JSON 数字写法且禁止指数|
|thresholds.imbalance_cap|拟议默认 5，范围 [1,1000000]|
|thresholds.min_accuracy|拟议默认 0.8，范围 [0,1]|

## 计算和边界

所有分区合并统计。序号均按输入清单从 1 开始。告警依据未舍入数值。

|条件|结果|
|---|---|
|train 与 val 或 test 的 ID 相同，或全文哈希相同|分别报 CRITICAL ID_LEAK、TEXT_LEAK，每个留出样本每种原因列出首个匹配训练样本|
|仅 val 与 test 重合，或同区不同 ID 文本重复|不报泄漏|
|最终标签或某票省略、null、空白或空串|CRITICAL MISSING_LABEL|
|标签标识未在 labels 中|CRITICAL UNKNOWN_LABEL|
|最大与最小类别频数比 <、=、> 上限|仅 > 报 WARNING IMBALANCE|
|存在零频类别|WARNING EMPTY_CLASS，类别比无定义，另有正频类别时同时报 IMBALANCE|
|标注员一致率 <、=、> 下限|仅 < 报 WARNING ANNOTATOR_OUTLIER，无有效对照报 WARNING NO_REFERENCE|
|无完整投票样本|WARNING NO_COMPLETE_ITEMS，三项一致性指标均无定义|
|机会一致率为 1|WARNING UNDEFINED_KAPPA，Kappa 无定义|

文本依次做 Unicode NFKC、casefold、首尾去空白及连续空白折叠为一个空格，再对 UTF-8 计算 SHA-256。保留标点和词间空格。泄漏核验独立于标签有效性，不检测语义近似或外部语料。

类别频数只计有效最终标签。每人仅用本人投票和最终标签都有效的样本计算一致率，参考标签偏差和小样本会影响判断。Kappa 仅要求全员投票有效，不依赖最终标签。泄漏记录仍纳入统计。

设 N 为完整样本数，m 为标注员数。两人用 Cohen，观察一致率 Po 为相同票样本占比，机会一致率 Pe 为两人各类别边际占比乘积之和。三人及以上用 Fleiss，按样本和类别的票数 c 求和，Po = Σc(c−1) / [Nm(m−1)]，Pe 为各类别总票占比的平方和。Kappa = (Po−Pe)/(1−Pe)，不加权。

## JSON 输出

|字段|含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议 / PENDING_POLICY_PARAM、辅助核验声明|
|thresholds|对象，imbalance_cap、min_accuracy 为生效的十进制字符串|
|sample_count、class_counts|总样本整数、按 labels 顺序的整数数组|
|agreement|对象，method 为 cohen 或 fleiss，items 为完整样本整数，observed、expected、kappa 分别为 Po、Pe、一致性系数|
|imbalance_ratio|最大与最小频数比|
|annotators|对象数组，index 为清单序号，evaluated、correct 为有效对照数和一致数，三者均为整数，accuracy 为一致率|
|alerts|对象数组，level 为 WARNING 或 CRITICAL，code 为上表代码，message 为中文说明，无告警时为空数组|

指标均为十进制字符串，ROUND_HALF_UP 保留六位小数，零统一为 "0"，无定义为 null。示例输出的 agreement.method 为 cohen，items 为 2，kappa 为 "1.000000"，class_counts 为 [1,1]，alerts 为空。Markdown 展示同一批结果。报告只用序号定位，不回显原文及标识。
