---
name: ocr-asr-ner-metrics-scorer
display_name: "OCR / 语音识别 ASR / 实体抽取 NER 确定性评测器（CER / WER / Entity-F1 / BBox-IoU）"
version: "1.0.0"
description: "Score one transcript, labeled spans and detection boxes offline with exact SLA comparisons."
description_zh: "离线计算字符与词编辑错误率、严格和部分重叠实体 F1、检测框 IoU 和验收预警。"
---
# 使用示例

Python 3.10+，仅标准库。在技能目录运行。默认输出中文 Markdown，输入源二选一。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

将以下单样本保存为 UTF-8 的 sample.json。

```json
{
  "text": {"reference": "货品 A", "hypothesis": "货品 a！", "ignore_case": true, "ignore_punctuation": true},
  "ner": {
    "gold": [{"id": "g", "start": 0, "end": 2, "label": "物料"}],
    "predicted": [{"start": 1, "end": 2, "label": "物料"}]
  },
  "bbox": {
    "gold": [{"box": [0, 0, 4, 2]}],
    "predicted": [{"id": "p", "box": [0, 0, 2, 2]}],
    "iou_threshold": "0.50"
  },
  "sla": {"cer": 0, "partial_micro_f1": "1", "bbox_recall": 1}
}
```

示例 CER、WER 均为 0，严格和部分微 F1 分别为 0、1，IoU 为 0.5，召回率为 1，退出 0。
内置脱敏演示触发 CRITICAL。有效输入默认退出 0，启用 --strict-exit 时有 CRITICAL 退出 2，否则为 0。参数或输入错误写入 stderr，退出 1。

## JSON 输入

根对象至少有 text、ner、bbox 中的一项，可选 sla。各模块相互独立，禁止未知字段、重复键和非有限数。
数值用 JSON 数字或普通十进制字符串（整数部分最多 12 位，可带负号），最多 12 位小数，负零归零。整数索引仅接受 JSON 整数。布尔值仅用于开关。

- text 需要字符串 reference、hypothesis。可选布尔 ignore_case、ignore_punctuation 均默认 false。先 casefold 再删除 Unicode P 类标点。规范化后每侧至多 10000 个码点，长度乘积至多 4000000。参考不能空或全空白，预测允许为空。
- ner、bbox 各需 gold、predicted 数组，每侧最多 200 条，两侧不可同时为空。每条可带同侧唯一 id，id 与 label 都是 1 至 64 个 Unicode 字母数字、下划线或连字符，区分大小写。
- ner 每条需要 start、end、label。按同一原文码点从零起算，0 ≤ start < end ≤ 1000000000，右端不含。独立于 text 规范化，调用方核对原文长度。
- bbox 每条需要 box 数组 [左,上,右,下]，坐标在闭区间 [0,1000000000]，宽高必须为正。可选模块字段 iou_threshold 在 [0,1]，默认 0.50。
- sla 为可选对象，默认空。仅可配置已提供模块的下表指标。所有默认及自定义阈值均为拟议 / PENDING_POLICY_PARAM。

|指标|小于阈值|等于阈值|大于阈值|
|---|---|---|---|
|cer、wer 上限 [0,10000]|通过|通过|CRITICAL|
|strict_micro_f1、strict_macro_f1、partial_micro_f1、partial_macro_f1 下限 [0,1]|CRITICAL|通过|通过|
|bbox_precision、bbox_recall 下限 [0,1]|CRITICAL|通过|通过|
|IoU 与 iou_threshold|不可配对|可配对|可配对|

## 规则与 JSON 输出

根对象含 policy、disclaimer、sla（阈值字符串）、alerts（数组，每项含 level、metric、actual、rule、limit，规则为 <= 或 >=），以及与输入同名的已选模块。计数与索引为整数，分数为六位小数字符串，Decimal ROUND_HALF_UP。阈值按普通十进制字符串输出，判定用精确交叉相乘，显示相同仍可能越界。

- text 含 ignore_case、ignore_punctuation 和 cer、wer。两者各含 n_ref、S、D、I、distance、error_rate、accuracy。CER 按 Unicode 码点含空白，WER 按空白切词，连续中文需预分词。Levenshtein 等字符走对角线，异字符同成本依次优先替换、删除、插入。距离为 S+D+I，错误率为距离除以 n_ref，可超过 1。准确率为 max(0,1−错误率)。
- 统计字段为 tp、fp、fn、precision、recall、f1。精确率为 TP/预测数，召回率为 TP/金标数，F1 为 2TP/(预测数+金标数)，分母为零记 0。
- ner 含 strict、partial，各含 by_type（类别到统计字段的映射）、micro（汇总统计字段）、macro_f1（两侧类别并集的 F1 等权平均）。同标签严格匹配要求两端相同，部分匹配要求交集长度大于零。
- bbox 含统计字段、iou_threshold、iou_matrix（预测行、金标列）、matches（从零起算的 [预测索引,金标索引] 数组）。IoU 为连续交面积除以并面积，边界接触为 0。阈值为 0 时无交集也可配对。
- 实体和框按预测顺序、金标顺序搜索增广路，求最大数量的一对一匹配，不优化 IoU 总和。重复内容按独立记录计数。

仅为辅助评测工具，不作为最终验收或审计结论。请使用脱敏数据，核对分词、标注与坐标系。工具不执行模型推理或跨样本汇总。

## 资源索引

- engine.py 提供命令行与内置演示。
- test_engine.py 提供 unittest 边界与命令行测试。
