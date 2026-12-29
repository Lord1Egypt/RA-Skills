---
name: bid-prequal-shortlist-audit
display_name: "招投标资格预审（有限数量制）量化打分、入围截断线与同分并列合规审计器"
version: "1.0.0"
description: "Check mandatory gates, weighted totals, shortlist ties and competition before bidding."
description_zh: "初审资格条件，复算有限数量制得分，识别同分截断、未脱敏与竞争不足风险。"
---
# 资格预审辅助核查

适用于招标前合格制与有限数量制预审。所有门槛、权重、同分与重招规则均为**拟议 / PENDING_POLICY_PARAM**。
本工具仅供辅助核查，不构成最终审计或法律结论。须对照适用规定与预审文件复核。
不核验证照、业绩和记录真伪，不处理开标后评标、联合体或框架协议。不采集时间区间或身份原文。

## 使用示例

在本技能目录用 Python 3.10+ 运行。将下方 JSON 保存为 case.json 即可试算。

~~~text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
~~~

--demo 与 --input 路径必选其一。--format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。
输入错误返回 1，错误写入标准错误流。正常输出返回 0，加 --strict-exit 时有 CRITICAL 返回 2，仅 WARNING 仍返回 0。
演示含未脱敏、总分冲突和同分扩围，严格模式返回 2。下例返回 0，截断线 70.00，依次入围 A01、A02、A03。

~~~json
{
  "mode":"limited", "min_years":3, "min_grade":2, "limit":3, "tie_break":"experience",
  "weights":{"finance":25,"experience":35,"team":25,"credit":15},
  "applicants":[
    {"id":"A01","license_valid":true,"audit_years":4,"grade":3,"credit_records":0,"litigation_records":0,"masked":true,
     "scores":{"finance":90,"experience":90,"team":90,"credit":90},"reported_total":"90.00"},
    {"id":"A02","license_valid":true,"audit_years":3,"grade":2,"credit_records":0,"litigation_records":0,"masked":true,
     "scores":{"finance":80,"experience":80,"team":80,"credit":80}},
    {"id":"A03","license_valid":true,"audit_years":3,"grade":2,"credit_records":0,"litigation_records":0,"masked":true,
     "scores":{"finance":70,"experience":70,"team":70,"credit":70}}
  ]
}
~~~

## JSON 输入

UTF-8，可带 BOM。拒绝重复键、多余字段、缺失必填项、非有限值和科学计数法。
数值可用普通十进制数或数字字符串，字符串整数部分最多十位，禁止布尔值冒充数值。
整数项不带小数点，百分权重和分数最多两位小数。负零按零处理。

|顶层字段|约束|
|---|---|
|mode|pass 合格制或 limited 有限数量制|
|min_years / min_grade|最低审计年数整数 0–100 / 最低等级整数 1–10，数大者高|
|applicants|0–10000 个申请对象，空数组代表无人申请|
|limit|仅 limited 必填，名额 N 为 3–10000 的整数|
|weights|仅 limited 必填，四项百分权重对象|
|tie_break|仅 limited 必填，include_all 或一个分项名|

pass 禁传后三项及申请人的计分字段。weights 和 scores 必须完整包含 finance 财务、experience 类似业绩、team 团队、credit 信用，各值 0–100。

|申请字段|约束|
|---|---|
|id|唯一脱敏编号，A 后跟 1–6 位半角数字|
|license_valid / masked|布尔值，证照有效 / 审查时身份已遮蔽|
|audit_years / grade|审计年数整数 0–100 / 等级整数 0–10|
|credit_records / litigation_records|已认定具有否决效力的失信 / 诉讼记录数，整数 0–999999|
|scores|limited 初审通过者必填，淘汰者可省|
|reported_total|limited 可选填报总分 0–100，提供时须有 scores|

## 判定及边界

|条件|处理|
|---|---|
|证照无效、年数或等级低于下限、任一否决数大于零|列出全部原因，淘汰且不计分。达到或超过下限且其余门槛满足即通过|
|通过数小于 3|CRITICAL RETENDER，拟议规则要求重新招标，暂停名单。等于或超过 3 不触发|
|masked 为 false|CRITICAL UNMASKED，含淘汰者，仅提示偏向风险，不推断实际偏袒|
|合格制且通过数足够|全部通过者按编号列示，无排名|
|权重和小于或大于 100.00|CRITICAL WEIGHT_SUM，停止计分与入围|
|权重和等于 100.00|Decimal 求和各原始分乘权重，再除以 100，仅在总分处 ROUND_HALF_UP 至两位|
|填报与复算总分不等|CRITICAL TOTAL_CONFLICT，按复算值模拟排名。未脱敏或总分冲突时名单仅供复核|
|通过数足够但小于 N|全部入围，无截断线。达到 N 时取第 N 位总分为线|
|第 N 与 N+1 位同分，include_all|WARNING TIE_ALL，线上并列者全部纳入|
|跨线同分，指定分项|分项高者优先，解开时 WARNING TIE_RESOLVED，仍跨线并列则 CRITICAL TIE_PENDING，暂停整份名单|

按两位总分降序，指定优先项时全部同分组再按该项原始分降序。排序键相同共用最前名次，之后跳号。
编号字典序仅稳定展示顺序，不裁决同分。竞争不足时仍可复算和排名，不生成截断线。

## JSON 输出

所有数值序列化为普通十进制字符串，分值与权重固定两位。布尔值保留原类型。

- policy、disclaimer 为拟议标记与辅助核查声明。mode、min_years、min_grade、limit、weights、tie_break 回显配置，合格制后三项为 null。
- min_pass 为竞争下限，passing 为通过数，retender 为是否触发重招的布尔值。
- applicants 按编号排列，每项含 id、masked、scores、reported_total、failures（中文原因数组，空表示通过）、total（复算分）、rank（名次）。未提供的分项或填报分、未计算的分数或名次为 null。
- cutoff 为截断分或 null，boundary_ids 为该总分全部编号，shortlist 为模拟入围编号数组。无结果时数组为空。
- alerts 为风险数组，每项含 level（WARNING 或 CRITICAL）、code（见上表）、message（中文提示）。无风险时为空数组。

## 资源索引

- engine.py 提供离线 CLI、演示与报告。
- test_engine.py 提供标准库回归测试，含本页示例实测。
