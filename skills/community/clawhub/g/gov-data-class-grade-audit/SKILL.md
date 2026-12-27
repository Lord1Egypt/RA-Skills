---
name: gov-data-class-grade-audit
display_name: 政务与企业数据字段级分类分级、脱敏策略覆盖率与空值零值分离体检器
version: "1.0.0"
description: Audit field grades, protection coverage, missing versus zero values and key integrity in a local JSON table.
description_zh: 离线检查字段分级、敏感列三项策略、空零转换、编号及表内关联冲突，输出风险矩阵与整改计划。
examples_zh:
  - 检查监测快照中的缺失读数是否被填成零
  - 核对敏感字段策略覆盖率与重复主键
---

# 政务与企业数据字段级分类分级、脱敏策略覆盖率与空值零值分离体检器

用于入库验收、时序快照迁移和数据目录复核。所有分级词表、控制要求、宽度及比较规则和评分参数均为**拟议 / PENDING_POLICY_PARAM**。仅用于辅助筛查，不构成最终审计、定密或合规结论。

## 运行

在技能目录使用 Python 3.10+ 标准库。将下方示例保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input PATH`。可选 `--format json|md` 默认 md，`--strict-exit` 使任一 CRITICAL 返回 2，否则成功返回 0（含仅 WARNING）。输入或参数错误返回 1，错误写入 stderr。`-h` / `--help` 显示帮助。演示严格模式返回 2。

## 输入

```json
{
  "primary_key": "sample_id",
  "fields": [
    {"name":"sample_id","type":"id","grade":"L2","width":4},
    {"name":"zone","type":"id","grade":"L2","references":["A"]},
    {"name":"record","type":"text","grade":"L3","tags":["敏感"],
     "policies":{"masking":true,"encryption":true,"access_audit":true}},
    {"name":"online","type":"number","grade":"L2"},
    {"name":"total","type":"number","grade":"L2"}
  ],
  "le": [["online","total"]],
  "rows": [
    {"values":{"sample_id":"0001","zone":"A","record":null,"online":0,"total":3}},
    {"values":{"sample_id":"0002","zone":"A","record":null,"online":0,"total":2},
     "original":{"online":null}}
  ]
}
```

示例严格模式返回 2。第二行命中 NULL_TO_ZERO，online 空值 0、零值 2，覆盖率 100.00%，质量分 90.00。

UTF-8 JSON 对象允许 BOM。拒绝重复键、未知键和类型错误。除注明可选外均必填。

- fields 为非空字段对象数组。name 唯一，type 为 id、number 或 text，grade 为 L1 公开、L2 内部、L3 敏感、L4 核心涉密之一。可选 tags 为标签数组，默认空。名称和标签匹配 `[a-zA-Z一-龥][a-zA-Z0-9一-龥_]{0,63}`，排除大小写任意的 NaN、Inf、Infinity。列引用区分大小写。
- 可选 policies 为对象，masking（脱敏）、encryption（加密）、access_audit（访问审计）分别为可选布尔值，缺省均视为未覆盖。
- 仅 id 可选 width（1 至 128 的 JSON 整数，单位为字符）及 references（无重复且非空值的父键数组，空数组代表无父键）。省略则跳过对应检查。primary_key 指向单个 id 列。
- 可选 le 为不重复的 [左列名,右列名] 数组，默认空。每对指向两个不同的 number 列。
- rows 为非空数组，每行含 values 对象，须完整列出所有列。可选 original 对象按相同列类型提供该行部分或全部原始值，缺省不推断转换。
- 所有列以 null 或空串表示缺失。id 使用 1 至 128 位 ASCII 字母、数字、下划线或短横线组成的字符串，保留前导零。text 为 UTF-8 文本，拒绝纯空白。number 接受普通十进制 JSON 数或匹配 `-?[0-9]{1,38}(?:\.[0-9]{1,18})?` 的字符串，整数部分最多 38 位，小数最多 18 位，负零归零。拒绝布尔数值、非有限数和指数数值。

## 分级与边界

仅检查名称与标签，忽略英文大小写，词条两侧必须为字符串边界或下划线。多命中取最高，无命中推断 L2。词表如下。

|推断|词条|
|---|---|
|L4|secret classified private_key master_key 核心涉密 涉密 私钥 密钥|
|L3|sensitive pii phone mobile email id_card id_number patient diagnosis password 敏感 手机号 身份证 身份证号 病历 诊断 密码|
|L2|internal employee 内部 员工|
|L1|public 公开|

执行级别取声明与推断较高者。下表除宽度警告外均为 CRITICAL。

|检查|触发及边界|
|---|---|
|UNDER_GRADED|声明低于推断触发，相等或更高通过|
|POLICY_GAP|执行 L3/L4 任一策略未覆盖，每列一项。L1/L2 免检|
|NULL_TO_ZERO|原始明确缺失且现值为数值零。正负非零、无原始证据或原本为零均不触发|
|ZERO_STRIPPED|原始与当前均为纯数字编号，仅移去一个或多个前导零，优先于宽度警告|
|SHORT_ID / LONG_ID|非空编号短于或长于 width 为 WARNING，等宽通过|
|NULL_PK / DUPLICATE_PK|主键缺失或非空键重复，重复从第二次起逐行报告|
|ORPHAN_FK|非空外键未精确命中 references|
|ORDER_CONFLICT|左值大于右值触发，小于或等于通过，任一缺失跳过|

## 输出

JSON 根对象包含以下字段。Markdown 展示概况、字段风险矩阵、风险明细与整改计划。

- title、policy、disclaimer 为标题、拟议标记及免责声明字符串。row_count、sensitive_fields、covered_fields、critical_count、warning_count 分别为行数、执行 L3/L4 列数、其中三项齐全列数、严重数、警告数，均为整数。
- coverage_pct 为 100 × covered_fields / sensitive_fields，分母为零返回 null。quality_score 为 max(0, 100 − 10 × critical_count − 2 × warning_count)。两者使用 Decimal 和 ROUND_HALF_UP，输出两位小数字符串。每条发现单独计分。
- field_matrix 按列顺序输出对象数组。field 为列名，declared、inferred、effective 为声明、推断、执行等级代码，missing_policies 为缺失策略键数组，nulls 为空值数，zeros 为零值数（非数值列为 null），risk 取最高严重度 OK、WARNING 或 CRITICAL，比较冲突标记双方。
- findings 为发现对象数组。level 为 WARNING 或 CRITICAL，code 取上表代码，field 为列名，row 为从 1 起的行号（字段定义问题为 null），other_field 为比较右列，first_row 为重复主键首次出现行号，后两者不适用为 null。
- remediation_plan 按发现顺序对 code 去重，每项含 code 和中文 action 字符串。

仅处理单表内存快照，时间可以数值时间戳参与同行比较。无法从单个零判断缺失来源，不解析 SQL、自由文本或时间间隔，不验证策略实际部署和父键集完整性。需人工复核词表漏判、误判及别名。报告含列名与行号，输入请使用脱敏样本和匿名列名。
