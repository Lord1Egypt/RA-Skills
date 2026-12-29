---
name: master-data-dedup-quality
display_name: "政企主数据（组织/人员/物料/设备）编码唯一性、标准化规则与疑似重复实体聚类核验器"
version: "1.0.0"
description: "Offline master data validation, bigram matching and golden record review for four entity types."
description_zh: "离线检查主数据编码、属性及父级关系，按名称聚类并给出保留建议和质量分。"
---
# 主数据质量核验

适用于目录迁移、批量导入和定期治理。本工具仅辅助核验，不构成最终审计结论。疑似重复和保留建议须人工复核。所有编码、必填、相似度阈值、保留及评分规则均为 **拟议 / PENDING_POLICY_PARAM**，包括调用方配置。

## 调用

在仓库根目录使用 Python 3.10+，仅依赖标准库。将下方示例保存为当前目录的 `sample.json`。

```bash
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。重复传入 `--input` 时，每个路径都检查控制字符，任一路径违规即返回 1，不读取文件。全部通过后只读取最后一个路径。`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。有效输入默认返回 0。加 `--strict-exit` 后仅 CRITICAL 返回 2（含演示），CLEAN 和 WARNING 仍为 0。参数、文件或输入错误返回 1，错误写入 stderr。

## JSON 输入

```json
{
  "threshold": "0.8",
  "metric": "dice",
  "required_attributes": ["类别"],
  "records": [
    {"master_id":"E02","type":"equipment","name":"样机－Ａ","attributes":{"类别":"试验"}},
    {"master_id":"E01","type":"equipment","name":"样机 a","parent_id":null,"attributes":{"类别":"试验","版本":"甲"}}
  ]
}
```

示例返回 WARNING，退出 0。两行标准化名称均为 `样机a`，Dice 为 4/4，建议保留属性更全的第 2 行，重复率 50.00%，质量分 50.00。

文件为 UTF-8（允许 BOM）。禁止重复键、未知结构字段、非有限数或指数写法。输入路径和 JSON 字符串（含键名）均禁止 C0、DEL 和 C1 控制字符（U+0000–U+001F、U+007F–U+009F）。JSON 字符串按解码后的内容检查，另禁格式字符、代理码、行分隔符和段分隔符（Unicode 类别 Cf、Cs、Zl、Zp）。长度按原文的 Unicode 码点计，包含首尾空白和下列忽略字符。禁用字符始终导致输入无效。

文本判空和名称标准化使用同一组忽略字符。下列十六进制码点范围包含两端，涵盖组合字素连接符 U+034F、变体选择符（含 U+FE0F）、盲文空白等。

```text
00AD 034F 061C 115F–1160 17B4–17B5 180B–180F 200B–200F 202A–202E
2060–206F 2800 3164 FE00–FE0F FEFF FFA0 FFF0–FFF8 1BCA0–1BCA3
1D173–1D17A E0000–E0FFF
```

去掉忽略字符后为空串或仅含空白的文本视为空值。仅 `attributes` 的值允许为空。编码、父编码和属性键通过判空后仍按原文精确比较。该规则按码点处理，无法识别所有字体下的视觉等价写法。忽略变体选择符可能合并不同字形，须人工复核。

|根字段|类型及要求|
|---|---|
|records|必填，1 至 1000 个行对象的数组|
|metric|可选，dice（默认）或 jaccard|
|threshold|可选，默认 0.8，十进制 JSON 数字或字符串，0 至 1，最多 12 位小数，禁止布尔值，负零归零|
|required_attributes|可选，0 至 64 个不重复属性键的数组，默认空，适用于全部类型|

阈值字符串须整串匹配 `-?[0-9]+(?:\.[0-9]+)?`，允许前导零。裸数字还须符合 JSON 数字语法。两种形式均禁止 `e` 或 `E` 指数，末尾的零也计入 12 位小数上限。报告中的阈值去除多余前导零及小数末尾的零，例如 `"00.800"` 输出为 `"0.8"`。

|行字段|类型及要求|
|---|---|
|master_id|必填文本，最长 128，按原文全局比较，区分大小写|
|type|必填，org 组织、person 人员、material 物料、equipment 设备|
|name|必填文本，最长 256，标准化后至少含一个字母、汉字或其他文字数字字符|
|parent_id|可选，缺省或 null 为根，否则为最长 128 的文本，允许跨类型引用|
|attributes|可选对象，默认空。键为最长 64 的非空文本（必填列表同限）。值为 null 或最长 256 的文本。null 和上述空值均按缺值处理，不计入 filled，也不增加保留优先级|

## 判定边界

|条件|处理|
|---|---|
|编码未整串匹配 `[A-Z][A-Z0-9_-]{0,63}`|INVALID_CODE|
|同编码出现至少两行|全部标 DUPLICATE_ID，保留原行|
|必填属性键超过 64 个|输入无效，退出 1，不生成逐行缺项清单|
|属性值含换行、制表符等禁用字符，或超过 256 个码点（含纯空格）|输入无效，退出 1，不生成报告|
|必填属性不存在或缺值|MISSING_ATTRIBUTE|
|父编码对应 0 行或多行|分别为 ORPHAN、AMBIGUOUS_PARENT，停止追踪该边|
|明确父边形成自环或多行环|仅环内行标 CYCLE|
|出现以上任一问题代码|CRITICAL，仍计算聚类|
|无交集或相似度小于阈值|不连边，阈值为 0 也要求有交集|
|同类型有交集且相似度等于或大于阈值|连边，疑似重复为 WARNING|

名称依次按以下规则标准化。

1. 所有类型先删除上述忽略字符，再依次做 NFKC 和 casefold。保留其他组合标记。例如在 `ab` 中间插入 U+034F 或 U+FE0F 后，标准化结果仍为 `ab`。
2. 仅组织名去一次末尾英文后缀。优先匹配 `co ltd`、`co limited`，再匹配 `limited`、`inc`、`ltd`、`corp`。在 `co` 与下一词之间以及后缀末尾允许零个或多个半角空格、点或逗号。后缀可从开头起匹配，也可跟在非字母数字且非组合标记的字符之后。汉字（CJK 统一或兼容表意文字）、平假名或片假名字母、韩文音节可直接连接后缀。例如 `样例Inc` 得到 `样例`，`CaféInc` 得到 `caféinc`，`ABC Co., Limited` 得到 `abc`。
3. 所有类型删除空白和 Unicode 标点，再对组织名去一次末尾的股份有限公司、有限责任公司、有限公司或公司。

按相邻字符二元组取集合，单字符用独立单元组。令交集大小为 I，两集合大小之和为 S。Dice 为 2I/S，Jaccard 为 I/(S−I)。用 Decimal 交叉相乘判定，展示值用 ROUND_HALF_UP。

按输入行序在类型内两两比较，取至少两行的连通分量。每次连接两个不同分量时保留一条证据边。簇内可能存在未直接达标的行对。依次优先选问题代码少、缺项少、已填属性多、编码字典序小、行号小的记录。即使全簇有严重问题也只给复核候选。名称相似可能来自同名或不同规格，未核验身份、来源及时效，不自动合并或写回。最坏比较次数随行数平方增长，分批运行无法发现跨批关系。输入及 JSON 回显须自行脱敏。

## 报告字段

JSON 根对象固定包含以下字段。行号从 1 起，计数和行号为整数，阈值和计算结果为定点字符串。引擎在内存中构建报告，所有行的 `missing` 合计最多 64,000 项。JSON 分块写入标准输出。

|字段|含义|
|---|---|
|policy、disclaimer|拟议标记和辅助核验声明|
|code_pattern、required_attributes、metric、threshold|实际编码正则、必填键数组、算法和阈值|
|status|按 CRITICAL、WARNING、CLEAN 优先级汇总|
|total、critical_rows、duplicate_count|总行数、有问题的行数、各簇除建议保留行外的行数之和|
|duplicate_rate_pct|100 × duplicate_count / total，两位小数|
|quality_score|100 × 未落入严重问题行与疑似冗余行并集的行数 / total，两位小数|
|records|按输入顺序的数组。每项含 row、master_id、type、parent_id（根为 null）、normalized_name（标准化名称）、filled（已填属性数，含选填项）、missing（按必填列表顺序排列的缺失键数组）、issues（严重问题代码数组）|
|clusters|数组。每项含 members（行号数组）、golden_row（保留候选行号）、links（证据边数组）。每条边含 a、b（行号）、numerator、denominator（整数分子分母）、similarity（六位小数）|

中文 Markdown 汇总规则标记、声明、算法与阈值、状态、统计、问题行、聚类及证据，用行号定位原始输入。
