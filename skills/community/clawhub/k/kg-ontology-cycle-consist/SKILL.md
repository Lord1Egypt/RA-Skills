---
name: kg-ontology-cycle-consist
display_name: "知识图谱本体（Ontology）类继承环路、孤立类、基数约束与属性域值域一致性审计器"
version: "1.0.0"
description: "Audit inheritance cycles, disjoint types, relation constraints and GraphRAG completeness offline."
description_zh: "离线检查类和属性继承、实体互斥、域值域与基数，计算覆盖、平均度、必填缺失和就绪评分。"
---
# 知识图谱本体与实例审计

适用于本体合并、关系导入和 GraphRAG 数据验收前的静态核对。
仅作静态检查辅助工具，不构成最终审计结论。

## 使用示例

在技能目录使用 Python 3.10+。将下方 JSON 存为 UTF-8 文件 input.json（可带 BOM）。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 使含 CRITICAL 的报告返回 2，否则成功生成报告返回 0（含仅 WARNING）。
无效参数、文件或数据返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。
演示包含正常关系、继承环、互斥、悬空和缺失，以上命令依次返回 2、0、0。

```json
{
  "classes": [
    {"id":"文档","disjointWith":["主题"]},
    {"id":"摘要","subClassOf":["文档"]},
    {"id":"主题","subClassOf":["概念"]},
    {"id":"概念"}
  ],
  "properties": [
    {"id":"归类","domain":"文档","range":"概念","minCardinality":1,"functionalProperty":true},
    {"id":"标注","domain":"摘要","range":"主题","subPropertyOf":["归类"]}
  ],
  "entities": [{"id":"文一","types":["摘要"]},{"id":"类一","types":["主题"]}],
  "triples": [{"s":"文一","p":"标注","o":"类一"}],
  "thresholds": {"minCoveragePct":"100.00"}
}
```

示例 metrics 按下表顺序为字符串 100、1、0、100，alerts 为空。

## JSON 输入

根对象必填以下四个数组，仅 thresholds 对象可选。拒绝未知字段及重复键。
ID 为非空字符串，区分大小写，不允许首尾空白、C0、DEL、C1、行或段分隔符及孤立代理码。
三张声明表各自按 id 唯一。引用数组不重复，引用必须存在，三元组目标例外。

|数组|每项必填|可选及默认|
|---|---|---|
|classes（非空）|id|subClassOf 父类 ID 数组、disjointWith 互斥类 ID 数组，默认空，禁止自身互斥|
|properties|id、domain 主体类 ID、range 目标类 ID|subPropertyOf 父属性 ID 数组默认空，minCardinality 默认 0，functionalProperty 为布尔值默认 false，maxCardinality 在普通属性上默认不限，在函数属性上默认 1|
|entities|id、types 非空类 ID 数组|无|
|triples|s 主体实体 ID、p 属性 ID、o 目标实体 ID，组合唯一|无|

数值接受非负普通十进制 JSON 数字或对应字符串，拒绝布尔值、科学计数法、非有限值及数字字符串中的空白。负零按零处理，校验时保留输入的小数位数。
基数须为整数值。函数属性（`functionalProperty: true`）仅在省略 `maxCardinality` 时默认上限为 1，显式指定的 0 或 1 优先。下限超过有效上限或函数属性显式上限超过 1 为输入错误。
例如把上例「归类」的 `minCardinality` 和 `maxCardinality` 都设为 0，子属性「标注」的一个目标仍计入「归类」，触发 `MAX_CARDINALITY`，加 `--strict-exit` 返回 2。

## JSON 输出与规则

根对象含 title 标题、policy 政策标记、disclaimer 免责声明（三者均为字符串）、
thresholds 完整阈值对象、metrics 指标对象、alerts 告警数组。
指标和阈值均输出十进制字符串，去掉小数末尾零。
每条告警包含字符串 level、code、message。消息中的每个 ID 均按 JSON 字符串单独加引号并转义，例如 `"文一" / "标注 / 标注" / "缺"`。Markdown 以中文表格和风险列表呈现，消息另作 Markdown 转义。

|level|code|触发边界|
|---|---|---|
|CRITICAL|CLASS_CYCLE、PROPERTY_CYCLE|沿父边回到当前路径，含自环，给出闭环证据，不枚举全部简单环|
|WARNING|ORPHAN_CLASS|与其他类之间的继承入边和出边均为零|
|CRITICAL|DISJOINT_TYPES|实体的显式类型与全部祖先的并集包含互斥对，单向声明即生效|
|CRITICAL|DOMAIN、RANGE|主体或已存在目标的类型集合缺少声明类|
|CRITICAL|DANGLING_TARGET|目标不存在，跳过该目标的值域检查|
|CRITICAL|MIN_CARDINALITY|属于域的实体有效目标数低于下限，包括无关系时|
|CRITICAL|MAX_CARDINALITY|同一主体声明目标数高于有效上限，含悬空及类型错误目标|
|WARNING|THRESHOLD|指标严格越界，等于阈值通过|

三元组同时归入原属性和所有祖先属性，逐项核对域与值域。目标存在且通过该三元组所有域和值域检查才计入有效数。
每个主体和属性按不同目标 ID 计数。环内按可达集合继续检查。
不推断缺失类型，不处理字面量、等价实体或完整 OWL 推理。

## 指标与阈值

下列默认值、配置值与评分口径均为 **拟议 / PENDING_POLICY_PARAM**。
thresholds 可部分覆盖，除平均度下限外均在 0 至 100 内。四项阈值的数字和字符串均最多两位小数，末尾零也计入位数。
例如 `-0.00` 通过且输出为 `"0"`，`0.000`、`-0.000`、`1.000` 及其字符串形式均返回 1。
用 Decimal 计算，指标按 ROUND_HALF_UP 舍入到两位后比较，分母为零取 0。

|metrics 字段|计算口径|thresholds 字段|默认通过边界|
|---|---|---|---|
|coveragePct|实体类型及祖先覆盖的不同类数 / 全部类数 × 100|minCoveragePct|≥ 80|
|averageDegree|两端存在的原始三元组数 × 2 / 实体数，含自环和类型错误边|minAverageDegree|≥ 1|
|missingPct|未满足下限的必填项数 / 全部必填项数 × 100，每个域内实体与正下限属性组合为一项|maxMissingPct|≤ 5|
|readiness|未舍入覆盖率 × (1 − 未舍入缺失率 / 100)|minReadiness|≥ 85|

评分只反映覆盖与必填完整性。即使满分也需单独核查严重告警。

## 资源索引

- engine.py 提供离线 CLI 与内置脱敏演示。
- test_engine.py 使用标准库 unittest 在当前进程内验证规则和 CLI 入口，不启动子进程。
- SKILL.md 说明输入、输出与审计边界。
