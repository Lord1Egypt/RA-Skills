---
name: ml-threshold-cost
display_name: "分类误判成本最优切点"
version: "1.0.0"
description: "Sweep tied scores together to minimize weighted binary classification error costs."
description_zh: "按误报、漏报单价和样本权重试算最低成本切点，标记非二元标签。"
---
# 分类误判成本最优切点

适用于分数越高越倾向正类、已知真实标签及两种错误单价的离线评估。
所有切点均为拟议 / PENDING_POLICY_PARAM。仅为辅助工具，须人工复核，不构成最终审计结论。
结果只反映所给样本，不保证未来表现。标签冲突时应先修正数据再决策。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input samples.json --format json --strict-exit
```

前两条使用含一条标签冲突的演示，分别返回 2、0。第三条的 samples.json 内容如下。

```json
{
  "fp_cost": 2,
  "fn_cost": "3",
  "samples": [
    {"id":"A","score":0.9,"label":1,"weight":2},
    {"id":"B","score":"0.60","label":0,"weight":"1"},
    {"id":"C","score":0.6,"label":1,"weight":1},
    {"id":"D","score":0.2,"label":0,"weight":2}
  ]
}
```

第三条返回 0。全负及切点 0.9、0.6、0.2 的成本依次为 9.00、3.00、2.00、6.00。
最优规则为分数 ≥ 0.6，判正 3 条。

## 接口与输入

- 必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。用 `-h` 或 `--help` 查看帮助。
- 正常出报告返回 0。启用 `--strict-exit` 后有 CRITICAL 返回 2。参数、文件或数据格式无效时返回 1，错误写入标准错误。
- UTF-8 JSON 可带 BOM。以下字段全部必填，禁止额外字段和重复键。
- 根对象含非负误报单价 `fp_cost`、非负漏报单价 `fn_cost` 及非空对象数组 `samples`。
- 每条含唯一非空字符串 `id`（区分大小写）、有符号分数 `score`、真实标签 `label` 和非负权重 `weight`。即使标签非二元，也须通过全部字段校验。
- `id` 禁止首尾空白、C0（U+0000–U+001F）、DEL 和 C1（U+007F–U+009F）、行或段分隔符（U+2028、U+2029）及孤立代理码。
- 数值可用普通十进制 JSON 数或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的完整字符串。仅字符串允许整数部分有多余前导零。两种形式均不接受科学计数法、非有限值或前置正号。拒绝布尔值和含空白的数值字符串。负零归零。

## 规则与边界

先全部判负，再按不同分数降序逐组判正。成本 = 误报权重 × fp_cost + 漏报权重 × fn_cost。
按单价、权重的位数和有效样本数设置局部 Decimal 精度，指数范围使用当前实现的 `MIN_EMIN` 至 `MAX_EMAX`。
乘积、累加和舍入进位可超出默认指数范围。实际可处理的位数受 Decimal 实现和可用内存限制。
以精确成本选择最优切点，仅展示成本按 ROUND_HALF_UP 舍入到分。

|条件|处理|
|---|---|
|分数 < 切点|判负，真实为 1 时计漏报|
|分数 = 切点或 > 切点|判正，真实为 0 时计误报，同分不可拆分|
|数值标签非 0、1|每条记 CRITICAL，仅对其余样本试算|
|权重为零|仍计入判正条数，错误成本贡献为零|
|新成本低于、等于或高于当前最小值|仅低于时替换，相等时保留判正条数更少者，高于时跳过|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、全部切点的政策状态和复核声明字符串。
- `fp_cost`、`fn_cost` 回显单价。`sample_count`、`valid_count` 是总条数、有效条数。
- `alerts` 按输入顺序列出对象，含 `level`（CRITICAL）、`code`（NON_BINARY_LABEL）、`id`、`label` 和中文 `message`，均为字符串。无冲突时为空数组。
- `candidates` 按扫描顺序列出候选对象。`best` 为最优候选对象。无有效样本时分别为空数组和 null。
- 候选含 `cutoff`（null 表示全部判负）、`positives`（判正条数）、`fp_weight`、`fn_weight`（误报、漏报权重和）、`exact_cost`（比较用精确成本）、`cost`（ROUND_HALF_UP 保留两位小数）。
- 条数为 JSON 整数，其余数值用十进制字符串，除 cost 外去掉小数末尾的零。

## 资源索引

- `engine.py` 提供 CLI、演示和两种报告。
- `test_engine.py` 在进程内验证百万位成本、输入校验、文档示例及 CLI 退出码。测试输入使用内存流或只读文件，不创建临时文件，不启动子进程。
