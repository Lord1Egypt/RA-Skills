---
name: privacy-k-anon-l-div-calc
display_name: "表格数据对外发布隐私保护 k-匿名性、l-多样性与重识别风险量化评估器"
version: "1.0.0"
description: "Audit declared identifiers, class risks and sensitive diversity offline. Estimate minimum row suppression and rank generalization candidates."
description_zh: "对开放数据、科研共享表格进行发布前统计检查，量化重识别风险和最少抑制行数。"
---
# 发布前隐私评估

仅供发布前辅助评估，依赖列角色声明，不构成最终审计、法律认证或发布许可。
可与数据分类分级工具配合。所有默认及自定义目标均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录运行，Python 3.10+，仅标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

```json
{
  "qi": ["band", "zone"],
  "direct": ["token"],
  "sensitive": "category",
  "k_target": 2,
  "l_target": 2,
  "rows": [
    {"id":"r1","band":"A","zone":"X","token":null,"category":"甲"},
    {"id":"r2","band":"A","zone":"X","token":"***","category":"乙"},
    {"id":"r3","band":"A","zone":"X","token":null,"category":"甲"},
    {"id":"r4","band":"B","zone":"X","token":null,"category":"甲"},
    {"id":"r5","band":"B","zone":"X","token":null,"category":"乙"}
  ]
}
```

示例有 2 类，最小 k 为 2，两种风险分别为 0.50000000 和 0.40000000。
首类熵不足，抑制一个甲即可，抑制率 20.00000000%，优先泛化 band。严格模式返回 2。

`--demo` 与 `--input <路径>` 必选其一，路径为 `-` 时读标准输入。
`--format` 取 json 或 md（默认）。完成返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，
无严重项仍返回 0。参数、读文件或输入异常返回 1，错误写入标准错误。

## JSON 输入

UTF-8 对象，可带 BOM。拒绝重复键、未声明字段、非有限数和布尔数值。

|字段|约束|
|---|---|
|qi|非空准标识列名数组，顺序用于打破并列|
|direct|直接标识列名数组，确认无此类列时显式传空数组|
|sensitive|单个敏感列名|
|rows|非空对象数组，每行恰含唯一辅助行号 id 和全部声明列|
|k_target|可选整数值，1 至 1000000000，默认 5|
|l_target|可选整数值，2 至 1000000000，默认 2|

列名匹配 `[A-Za-z_][A-Za-z_0-9]{0,63}`，区分大小写，不得重复或占用 id。
id 和分类值均为无首尾空白的非空可打印字符串，按原文精确匹配。
直接标识也可为 null，仅 null 和完整的三个星号视作已清除。
id 仅作去重，发布前须移除。请预先完成分箱，使用无敏感信息的列名。

## 规则与边界

按全部 qi 值组成的元组分组。下表任一命中均为 CRITICAL，允许同时命中。

|代码|触发|通过该项|
|---|---|---|
|DIRECT_IDENTIFIER|未遮盖单元格数 > 0|等于 0|
|K_LOW|类大小 < k_target|等于或大于|
|HOMOGENEITY|不同敏感值数等于 1|大于 1|
|DISTINCT_LOW|不同敏感值数 < l_target|等于或大于|
|ENTROPY_LOW|自然对数熵 H = −Σ p ln(p) < ln(l_target)|等于或大于|

p 为类内敏感值频率。Decimal 精度 60，接近熵边界时用整数幂比较。
比例、熵及百分数用 ROUND_HALF_UP 保留八位小数，零写作 "0"，判定先于显示舍入。

## JSON 输出

|字段|类型及含义|
|---|---|
|title, policy, disclaimer|字符串，标题、参数标记、辅助评估声明|
|status, critical_codes|OK 或 CRITICAL，及全表直接标识代码数组|
|k_target, l_target, entropy_floor|两个整数目标及熵下限字符串|
|total_rows, num_classes, min_k, unmasked_cells|整数，总行数、类数、最小类大小、未遮盖单元格数|
|prosecutor_risk, marketer_risk|概率字符串，分别为 1/min_k 和 num_classes/total_rows|
|classes|按首次出现排序的对象数组，含整数 class_id（从 1 起）、size、distinct_l、suppress_rows，字符串 entropy 和数组 critical_codes|
|suppression_rows, suppression_pct, remaining_rows|最少抑制行数、占原表百分数的字符串、剩余行数|
|fragmentation|按 qi 顺序的对象数组，含字符串 column、整数 cardinality（基数）和 merged_classes（移除该列减少的类数）|
|generalize_first|字符串，按减少类数、基数降序，最后按声明顺序选首列|

## 整改与局限

直接标识须单独清除。固定分组，只允许删除行。大小或不同值数不足的类整类删除。
其余类在给定保留量下尽量均分频次，稀有值最多保留原频次，从而最大化熵。
按统一频次上限二分，再检查相邻上限之间的整数分配，选择满足全部目标的最大保留量。
剩余为零表示无可行非空发布集。泛化建议基于完全合并该列取值，调整后须重算。
不推断漏报的列角色，不识别自由文本中的标识，不模拟外部关联、语义相似性或总体抽样偏差。
报告不回显原始行值，仍须控制统计结果的访问。

## 资源索引

- `engine.py` 离线计算与报告
- `test_engine.py` 单元和命令行测试
