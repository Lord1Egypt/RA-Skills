---
name: drg-dip-case-grouping-audit
display_name: "医院病案首页医保 DRG/DIP 入组编码规范校验、主诊断漏编与高倍率费用预警核验器"
version: "1.0.0"
description: "Offline auxiliary DRG/DIP coding QA and cost outlier screening for de-identified cases."
description_zh: "按输入的拟议规则预审病案首页诊断、操作、入组风险及费用倍率。"
---
# 医院病案首页医保 DRG/DIP 入组编码规范校验、主诊断漏编与高倍率费用预警核验器

仅供编码辅助质控，不作正式入组、医保结算、最终审核或临床建议。全部规则、基准与阈值均为**拟议 / PENDING_POLICY_PARAM**。仅输入脱敏代号与结构化字段。适用于上报前批量检查和费用异常复核。

## 运行

Python 3.10+，在技能目录执行。互斥必选 `--demo` 或 `--input <path.json>`，可选 `--format json|md`（默认 md）、`--strict-exit`，`-h/--help` 查看帮助。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input cases.json --format json --strict-exit
```

有效输入默认退出 0。严格模式下任一 CRITICAL 退出 2，仍输出完整报告，仅 WARNING 或无告警退出 0。参数或输入错误退出 1，错误写入 stderr，整批不出报告。

## cases.json 示例

```json
{
  "high_threshold": "3.0",
  "diagnosis_rules": [
    {"code":"J18.9","sex":"ANY","min_age":0,"max_age":150}
  ],
  "cases": [{
    "case_id":"QA_A","sex":"F","age_years":42,
    "admission":"2026-01-01","discharge":"2026-01-06",
    "principal":"J18.9","secondary":[],"procedures":[],
    "group_status":"GROUPED","actual_cost":"4800.50","group_benchmark_cost":5000
  }]
}
```

示例退出 0，住院 5 天，倍率 0.960100，NORMAL，估算盈余 199.50 元，无告警。

## 输入约定

UTF-8 JSON 对象，可带 BOM。各层禁止重键和额外字段，除标明可选外均必填。数组各限 1000 项。数值可用 JSON 数或十进制字符串，整数部分 1 至 10 位，小数可省略或 1 至 2 位，不接受布尔、指数、非有限数、负值（负零归零）。年龄及年龄上下限须为 0 至 150 的整岁值。

- 根对象含非空病例数组 `cases`、规则数组 `diagnosis_rules`（可空）、可选高倍率 `high_threshold`（2 或 3，默认 2）。
- 每条规则含唯一合法诊断码 `code`、`sex`（M/F/ANY）、`min_age`、`max_age`，下限不得大于上限。逐码精确匹配，无前缀推断。
- 每例 `case_id` 为批内唯一字符串，大写英文字母开头，共 1 至 24 个大写英文字母、数字、下划线或短横线，禁止连续 11 位数字。`sex` 为 M/F，`age_years` 为整岁。`admission`、`discharge` 为有效 YYYY-MM-DD，出院不得早于入院。
- `principal` 可选，诊断码字符串或 null。`secondary` 为次诊断数组，每项含字符串 `code`、`severity`（NONE/CC/MCC）、布尔 `supported`（有检验或治疗支持标记为 true）。
- `procedures` 为操作数组，每项含字符串 `code`、日期 `date`（YYYY-MM-DD）、布尔 `surgery`（手术）、布尔 `anesthesia`（有麻醉记录）。无次诊断或操作用空数组。
- `group_status` 为上游 GROUPED/UNGROUPED/QY。`actual_cost` 为非负实际费用，`group_benchmark_cost` 为正组基准费用，均以元计，最大 9999999999.99。未入组时亦须提供拟议比较基准。

## 规则及边界

下表均为拟议 / PENDING_POLICY_PARAM。编码仅校验本工具接受的格式子集，采用 ASCII 数字及大写字母，全串匹配。

|条件|结果|
|---|---|
|主诊断缺字段、null、空或全空白|CRITICAL MISSING_PRINCIPAL|
|ICD-10 不符合 `[A-Z][0-9]{2}(?:\.[0-9A-Z]{1,4})?` 或 ICD-9-CM-3 不符合 `[0-9]{2}\.[0-9]{1,4}`|CRITICAL INVALID_ICD10 或 INVALID_ICD9CM3|
|合法诊断码在主次或次次间重复|CRITICAL DUPLICATE_DX|
|合法诊断未匹配规则|WARNING NO_DX_RULE，跳过该码性别年龄检查|
|规则非 ANY 且性别不同，或年龄小于下限或大于上限（等号通过）|分别 CRITICAL SEX_CONFLICT、AGE_CONFLICT|
|CC/MCC 且 supported 为 false|WARNING UNSUPPORTED_CC|
|操作日期早于入院或晚于出院（两端通过）|CRITICAL OUTSIDE_STAY|
|手术缺麻醉记录，或手术且出入院日期差为 0|分别 WARNING CHECK_ANESTHESIA、SAME_DAY_SURGERY|
|UNGROUPED / QY / GROUPED|CRITICAL UNGROUPED / WARNING QY / 无状态告警|
|实际费用 < 基准 × 0.4|LOW_OUTLIER，同名 WARNING|
|实际费用在基准 × 0.4 至基准 × 高倍率闭区间|NORMAL，无倍率告警|
|实际费用 > 基准 × 高倍率|HIGH_OUTLIER，同名 WARNING|

## 输出与限制

JSON 根含字符串 `disclaimer`、`policy`、`low_threshold`、`high_threshold` 及按输入顺序的 `cases` 数组。每例含以下字段。

- 字符串 `case_id`、`group_status`、`los_days`（出院减入院的天数）、`classification`（见表）。
- 定点字符串 `actual_cost`、`group_benchmark_cost`、`estimated_profit_loss`（基准减实际，负值为亏损），均两位小数。`cost_ratio` 为实际除以基准，显示六位小数。Decimal 精度 50，ROUND_HALF_UP，分档直接比较金额乘积，舍入只影响展示。
- `alerts` 为数组，无告警时为空。每条含字符串 `level`（CRITICAL/WARNING）、`code`（见表）、`field`（病例内字段路径，下标从 0 开始）、`message`（中文说明）。Markdown 按病例展示相同费用、分档和告警。

不查官方码库，不推断真实诊断、严重程度或麻醉必要性，不从病历文本提取证据。示例等级与规则仅用于演示。入组状态由上游提供，费用差额仅作情景估算，异常须人工回查原始记录。
