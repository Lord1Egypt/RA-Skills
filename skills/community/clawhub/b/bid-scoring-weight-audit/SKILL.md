---
name: bid-scoring-weight-audit
display_name: 招标文件评标办法分值加总错位、价格分权重红线与扣分逻辑冲突审计器
version: "1.0.0"
description: Audit tender score totals, price weights, scoring methods and deduction caps offline.
description_zh: 发布或投标前核对百分制评分矩阵，定位分值错位、权重越界、重复编号和评分冲突。
examples_zh:
  - 核对货物价格权重是否达到拟议下限
  - 排查服务评分表中的重复编号和超额扣分
---

# 评标办法分值与权重审计

仅为辅助工具，不构成最终审计或法律意见。所有区间均为拟议 / PENDING_POLICY_PARAM，尤其是服务类 30% 上限，须人工核实项目适用规则。适用于发布前校核和投标前复核。请先将文件整理成脱敏矩阵，本工具不读取原文、不推断条款含义，也不验证录入真实性。

## 命令

从仓库根目录运行。将下方示例另存为 matrix.json。

```console
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input matrix.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h/--help` 显示帮助。参数、读取或输入错误向 stderr 输出 [ERROR]，退出 1。有效报告默认退出 0，启用 `--strict-exit` 后有 CRITICAL 退出 2，无告警或仅 WARNING 退出 0。上述三条依次返回 2、0、0。

## 输入示例

```json
{
  "kind": "goods",
  "policy": {"min_pct": "30.00", "max_pct": 100},
  "categories": {
    "price": {"max_score": 30, "items": [
      {"id": "P", "max_score": 30, "declared": "objective", "method": "formula", "quantified": true}
    ]},
    "tech": {"max_score": 50, "items": [
      {"id": "T", "max_score": 50, "declared": "subjective", "method": "judgment", "quantified": true}
    ]},
    "commercial": {"max_score": 20, "items": [
      {"id": "C", "max_score": 20, "declared": "objective", "method": "formula", "quantified": true, "deduction_cap": 20}
    ]}
  }
}
```

UTF-8 JSON 可带 BOM。各层拒绝重复键和额外字段。除明确可选外均必填。

- 根对象 kind 为 goods（货物）或 services（服务）。可选对象 policy 同时提供 min_pct、max_pct，按百分数完整替换默认区间，下限不得大于上限。
- categories 对象固定含 price、tech、commercial 三个分类对象。每类有 max_score 和 items 数组。零分类分必须配空数组，正分配 1 至 1000 个子项，三类总和须为正。
- 子项对象 id 为 1 至 40 位 ASCII 字母、数字、下划线或连字符，以字母开头，全表区分大小写。max_score 为正。可选 deduction_cap 为累计扣分上限，缺省 0。
- declared 取 objective（客观）或 subjective（主观），method 取 formula（按确定规则计分）或 judgment（人工裁量）。quantified 为布尔值，表示是否有量化标准。须由录入人按实际规则分别标注，含糊标准标 false。
- 分值和百分数限 0 至 100 的普通十进制 JSON 数或字符串，整数部分 1 至 3 位，小数部分如有则 1 至 2 位。不接受布尔值、空白、加号、指数、非有限数。负零归零。

## 判界

|检查|通过条件|不满足时的 code|
|---|---|---|
|分类合计|恰为 100.00|TOTAL_SCORE|
|每类子项满分合计|恰等于该类满分|ITEM_SUM|
|货物默认价格权重（拟议）|30% 至 100%，含端点|PRICE_BAND|
|服务默认价格权重（拟议）|10% 至 30%，含端点|PRICE_BAND|
|自定义权重（拟议）|min_pct 至 max_pct，含端点|PRICE_BAND|
|编号|全表首次出现|DUPLICATE_ID|
|声明与方法|objective 配 formula 或 subjective 配 judgment|TYPE_CONFLICT|
|扣分上限|小于或等于子项满分|CAP_EXCEEDED|
|量化标准|quantified 为 true|VAGUE_CRITERIA|

末行为 WARNING，其余为 CRITICAL。重复项仍按原表计入加总。即使总分错位，仍以价格分类满分除以实际分类总和乘 100 判定权重，Decimal 交叉相乘精确比较，展示用 ROUND_HALF_UP 保留两位。

## 输出

JSON 根对象包含以下字段，所有分值、百分数均为两位小数字符串。

- title、disclaimer、kind 分别为标题、辅助审计声明和输入类型。
- policy 对象含 tag（拟议 / PENDING_POLICY_PARAM）、source（default 或 custom）、min_pct、max_pct。
- total_score 为分类合计，price_pct 为价格权重。categories 下 price、tech、commercial 各含 max_score 和 item_sum（子项合计）。
- alerts 为数组，无告警时为空。每条含 level（CRITICAL 或 WARNING）、code（见表）、path（分类集合、分类或从 0 起算的子项路径）、message（中文说明）。

示例输出中 total_score 为 "100.00"，price_pct 为 "30.00"，alerts 为空数组。Markdown 按分值复核、风险提示分节展示。
