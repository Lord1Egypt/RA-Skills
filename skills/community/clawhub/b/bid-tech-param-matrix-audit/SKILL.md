---
name: bid-tech-param-matrix-audit
description: 招投标星标参数偏离扣分、人员资质社保防重计分与业绩四件套查重核验器。Offline audit of bid deviations, evidence pages, staff eligibility, contract and IP reuse.
---

# 招投标星标参数偏离扣分、人员资质社保防重计分与业绩四件套查重核验器

技能标识 `13_bid_tech_param_matrix_audit`，版本 1.0.0。Python 3.10+，仅标准库，离线运行，结果写到标准输出。

## 触发场景与用法

投标前复核 ★ 实质性条款、▲ 截图页码、一般参数扣分，排查人员多岗多证重复计分、社保断月、合同四件套缺失、满意度跨项复用及软著重复申报时使用。先逐条录入要求和响应，统一人员、合同与知识产权的脱敏代号，再按行号回查原件。所有项目口径均为拟议（PENDING_POLICY_PARAM），须对照本次采购文件确认。

在仓库根目录运行。将下方示例保存为当前目录的 `input.json` 即可试算。

```powershell
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json
```

`--demo` 与 `--input` 必选其一。默认 Markdown。有效输入默认退出 0，严格模式仅有警告或正常仍为 0，任一 CRITICAL（含冲突）返回 2，仍输出报告。输入或参数错误返回 1，错误写入标准错误流。演练为合成数据，包含严重问题。

## UTF-8 JSON 输入

```json
{
  "policy": {
    "deadline": "2026-04-15", "months": 3, "social_mode": "continuous",
    "start": "2024-01-01", "end": "2026-04-14", "min_amount": "500000",
    "cap": "30", "important": "2", "general": "1"
  },
  "parameters": [
    {"id":"T1","kind":"★","response":"met"},
    {"id":"T2","kind":"▲","response":"positive","page":18},
    {"id":"T3","kind":"general","response":"met","proof_required":true,"page":21}
  ],
  "team": [
    {"person":"P-A","role":"经理","item":"管理","group":"核心岗",
     "required":["软考高级","PMP"],"certificates":["软考高级","PMP"],
     "social":["2026-01","2026-02","2026-03"]}
  ],
  "cases": [
    {"id":"C-A","item":"业绩","date":"2025-06-01","amount":"500000",
     "proofs":["contract","acceptance","invoice","satisfaction"]}
  ],
  "ip": [{"id":"IP-A","item":"软著","proof":true}]
}
```

根对象五个字段必填。除下列可选字段外，示例键均必填。拒绝未知字段、重复对象键、重复的数组内证据代号和非有限数值。代号区分大小写，允许 1 至 64 个文字、数字、下划线及 `.+#-` 字符，禁止录入身份信息。日期用 YYYY-MM-DD，月份用 YYYY-MM。金额和分值用非负十进制字符串或 JSON 数字，整数最多 16 位，小数最多 6 位，建议直接用普通十进制字符串。

|字段|类型与含义|
|---|---|
|policy|对象。deadline 截标日，months 整数 3 或 6，social_mode 可选 continuous（默认）或 any。签约起止日 start ≤ end ≤ deadline。min_amount 为元，cap 为正的技术满分，important、general 为各类每项扣分。百项方案可设 59、0.59、0.59|
|parameters|非空对象数组。id 为条款代号，kind 为 ★、▲ 或 general。response 为 met 满足、positive 正偏离、negative 负偏离或 missing 未响应。可选 proof_required 布尔值默认 false，page 正整数，缺省或 null 表示无索引|
|team|对象数组。person 人员、role 岗位、item 计分项均用代号。可选 group 为互斥组代号，默认 default。required 非空必备证书代号数组，certificates 已核证书代号数组，social 已核社保月份数组|
|cases|对象数组。id 为合同代号，item 为计分项代号，date 为签约日，amount 为元。proofs 数组仅允许 contract 合同、acceptance 验收、invoice 发票、satisfaction 满意度|
|ip|对象数组。id 为权利代号，item 为计分项代号，proof 布尔值表示证明是否齐备|

team、cases、ip 可为空数组，此时仅表示未提交相应记录。每名人员同组多证合并成一行，组内各岗位和计分项互斥。仅在规则允许兼任时分组。不同计分项的同一合同必须沿用相同 id。

## 拟议判定与边界

|核验|条件|处理|
|---|---|---|
|技术|negative 或 missing，或必备证明缺页码|★ 为 CRITICAL 并标记废标风险，其余为 WARNING。▲ 永远必备，其他条款可单独开启。多种原因每行只扣一次|
|分值|累计扣分小于、等于、大于 cap|依次为差额、零、零。★ 不作数值扣分。Decimal 原值累计，展示分数按 ROUND_HALF_UP 保留两位，逐行展示值相加可能有舍入差|
|重复条款|相同 id 再次出现|CRITICAL，仅首行扣分，所有 ★ 行仍检查废标风险|
|证书与社保|缺任一必备证书，或窗口不足|WARNING。截标当月不计，向前取完整 3 或 6 月。continuous 每月齐备才通过，any 至少一月，窗口外月份无补偿作用|
|人员|相同 person 与 group 第二次及以后出现|CRITICAL，后行不可计，换岗或换计分项仍冲突|
|业绩|签约日早于 start 或晚于 end，金额小于 min_amount，或四件套缺任一项|WARNING，边界日期和等额均通过，金额比较前不舍入。所有合同计分项执行相同四件套要求|
|知识产权|proof 为 false|WARNING，不可计|
|合同或权利|各自数组内同 id 同项重复或跨项复用|CRITICAL，分别标记 DUPLICATE 或 CROSS_ITEM，后行不可计|

人员、合同、权利的首行即使有缺陷仍占用代号，按原顺序复核，修正后重跑。仅无问题行计入可计数量。冲突本身不直接判定废标。

## JSON 输出结构

- 根对象含字符串 skill_id、version、policy_status（固定 PENDING_POLICY_PARAM），对象 policy（补全默认模式，金额与分值为字符串），月份字符串数组 social_window。
- summary 对象含 severity（OK、WARNING、CRITICAL 取最高），整数 critical、warnings 按问题条数统计，布尔 disqualified 仅表示 ★ 风险。raw_deduction、deduction、technical_score 分别为封顶前扣分、实际扣分、参考技术分，均为两位小数字符串。eligible_counts 对象按 team、cases、ip 返回可计行数整数。
- parameters、team、cases、ip 为原顺序对象数组，公共字段为从 1 起的整数 row、代号 id（人员取 person）和字符串 severity。parameters 另含 kind、response、proof_required、page、封顶前 deduction 字符串。其余三表均含 item 和布尔 eligible。team 另含 role、group、missing_certificates 和 uncovered_months 两个缺项数组（any 模式也列未覆盖月份）。cases 另含 date、amount 字符串和 missing_proofs 数组。ip 另含布尔 proof。
- issues 为问题对象数组，每条含 section 表名、row 行号、id 代号、severity 级别、code 机器码、message 中文原因。无问题时为空数组。

## 局限

只核验已录入行及声明的材料，无法发现完全漏录的条款、岗位或异名重复。缺响应请保留该行并填 missing。页码仅检查是否有正整数索引，截图内容、证书有效期、社保盖章、业绩同类性与权属须人工核原件。不同证明组合的项目须另行复核。人员、业绩及知识产权仅统计可计行数，无主观分或总分预测。报告供预审，最终结论以正式评审为准。
