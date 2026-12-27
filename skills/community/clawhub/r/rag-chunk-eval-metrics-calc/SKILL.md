---
name: rag-chunk-eval-metrics-calc
display_name: 企业 RAG 知识库检索质量（Recall@K / MRR / NDCG / 引用溯源率）确定性评测核验器
version: "1.0.0"
description: Deterministic offline RAG ranking, grounding and citation checks with Decimal arithmetic.
description_zh: 根据相关块集合、返回顺序、文档名册和人工断言标注，核算检索指标与引用质量，定位逐题失分原因。
examples_zh:
  - 比较知识库切块调整前后的 Recall@5 和 NDCG@5。
  - 找出未在册引用、无支撑断言和重复返回的块。
---

# 企业 RAG 检索质量核验

适用于离线回归测试、切块策略评估与验收前自查。仅供辅助核验，不构成最终审计或验收结论。所有默认和自定义 SLA 阈值均为**拟议 / PENDING_POLICY_PARAM**。

## 命令

Python 3.10+，在仓库根目录执行。将下方示例保存为 UTF-8 文件 `benchmark.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input benchmark.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。正常输出返回 0，启用 `--strict-exit` 后 CRITICAL 返回 2。参数或输入错误返回 1，错误写入标准错误流。演示包含正常与异常题，严格模式返回 2。

## 输入

```json
{
  "k": 2,
  "doc_ids": ["guide"],
  "thresholds": {"precision": "0.50", "broken_rate": 0},
  "queries": [
    {
      "id": "Q1",
      "relevant": ["A"],
      "retrieved": ["A", "B"],
      "claims": [{"supported": true, "doc_id": "guide"}]
    }
  ]
}
```

示例严格模式返回 0，状态 OK。precision 为 "0.5"，recall、hit_rate、mrr、ndcg、trace_rate 均为 "1"，其余比率均为 "0"。

- 所有对象禁止重复键和未知字段。ID 为区分大小写的 1 至 64 位 ASCII 字母、数字、下划线或连字符组合。仅输入脱敏 ID。
- 顶层必填 doc_ids（非空唯一文档 ID 数组）、queries（非空查询数组）。可选 k（1 至 10000 的 JSON 整数，默认 5）、thresholds（下表指标到阈值的对象，逐项覆盖或新增，未覆盖的默认项保留）。
- 每题必填 id（全批唯一）、relevant（非空唯一相关块 ID 数组）、retrieved（从首位开始的有序块 ID 数组，允许空和重复）、claims（非空断言数组）。块 ID 与文档 ID 分属不同集合。
- 每条断言必填布尔值 supported，表示已有标注。可选 doc_id 为单个文档 ID，省略、null 或空串均计缺失。
- 阈值为 [0,1] 内的 JSON 数值或普通十进制字符串，最多 12 位小数。字符串整数部分为 0 或 1，可带负号表示负零。布尔值、非有限数无效。

## 计算与边界

检索指标取各题算术平均。前 K 位中重复块占位，只有首次出现计分。H 为其中命中的不同相关块数，R 为相关块总数。质量比率按整批计数汇总后相除。

|指标键|口径|拟议 / PENDING_POLICY_PARAM 默认值|通过条件|
|---|---|---|---|
|precision|H / K，返回不足 K 仍除以 K|未启用|≥|
|recall|H / R|0.85|≥|
|hit_rate|H 大于 0 记 1，否则 0|未启用|≥|
|mrr|完整列表首个相关块排名的倒数，未命中为 0|0.70|≥|
|ndcg|前 K 的 DCG / 理想 DCG|未启用|≥|
|unsupported_rate|supported 为 false 的断言数 / 断言数|0.05|≤|
|broken_rate|缺失或未在册的引用数 / 断言数|未启用|≤|
|trace_rate|在册引用数 / 断言数|未启用|≥|
|duplicate_rate|前 K 重复出现次数 / 前 K 实际返回数，分母为零记 0|未启用|≤|

二元相关性下，DCG 累加每个首次命中的 1 / log₂(i+1)，排名 i 从 1 起。理想排列前 min(K,R) 位均命中。log₂(x) 用 Decimal 的 ln(x) / ln(2) 计算。计算精度 50 位有效数字，指标统一按 ROUND_HALF_UP 保留 30 位小数后比较和输出，去除末尾小数零，负零归零。下限仅小于阈值失败，上限仅大于阈值失败，等于均通过。

## JSON 输出

- 顶层 policy（拟议标识）、disclaimer（辅助核验声明）、k（整数）、thresholds（生效阈值对象）、status、summary（整批结果）、queries（按输入顺序的逐题结果数组）。所有阈值和指标均为定点十进制字符串。
- summary 和每题均含 scores（表内全部指标）、counts（整数对象，claims 断言数、unsupported 无支撑数、broken 失效引用数、slots 前 K 实际返回数、duplicates 重复次数）、failed（未通过的指标键数组）。
- 每题另含 id、missed（前 K 未召回的相关块 ID，按字符排序）、duplicate_ranks（前 K 重复位置）、unsupported、missing、unknown（分别为无支撑、缺失引用、引用未在册的断言序号数组）。所有位置从 1 起。
- 整批有未通过项为 CRITICAL。否则任一题有未通过项、无支撑、失效引用或重复块为 WARNING，其余为 OK。Markdown 展示整批指标、阈值与逐题诊断。

工具不读取原文、不推断事实或语义相似度。引用可溯源仅表示文档 ID 在册，断言支撑标注独立核算。评测依赖所提供的名册和相关性标注，无法验证其完整性。
