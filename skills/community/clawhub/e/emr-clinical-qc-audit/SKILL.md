---
name: emr-clinical-qc-audit
display_name: 医院电子病历内涵质控逻辑冲突、核心制度缺失与扣分循证核验器
version: "1.0.0"
description: Screen one structured EMR encounter for conflicting records, documentation gaps and traceable QC deductions.
description_zh: 对单次脱敏住院记录进行辅助质控，列出冲突、待补资料、规则定位与扣分。
examples_zh:
  - 核验危急值处置、交接和用药过敏编码冲突
  - 核对三级查房、术前讨论、知情同意和会诊响应时限
---

# 医院电子病历内涵质控逻辑冲突、核心制度缺失与扣分循证核验器

仅供辅助质控筛查，非最终审计结论，不构成临床诊断或医疗建议。请人工复核原始记录。
所有适用标记、时限、等级和分值均为拟议 / PENDING_POLICY_PARAM，不代表法规或统一标准。

## 使用

适合在出院归档前核对结构化台账或在补录后复查。Python 3.10+，仅用标准库，在仓库根目录运行。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一，路径为 `-` 时读标准输入。UTF-8 可带 BOM。
`--format json|md` 默认 json。成功返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，只有 WARN 仍返回 0。输入、读取或参数错误写标准错误并返回 1。`-h` 或 `--help` 显示帮助。
演示为合成记录，得分 67.00，严格模式返回 2。

## 输入示例 case.json

```json
{
  "id": "CASE_B",
  "sex": "F",
  "admitted_at": "2025-04-01T08:00:00",
  "discharged_at": "2025-04-06T10:00:00",
  "sla_hours": "1.5",
  "rounds": {"L1": true, "L2": true, "L3": null},
  "diagnoses": [{"id": "DX_A", "applies_to": "F"}],
  "allergies": ["DRUG_A"],
  "medications": [{"id": "RX_A", "code": "DRUG_B"}],
  "labs": [{"id": "LAB_A", "critical": true, "action": false, "order": true, "handover": true}],
  "surgeries": [{"id": "OP_A", "discussion": false, "consent": true}],
  "consultations": [{"id": "REQ_A", "requested_at": "2025-04-01T09:00:00", "responded_at": "2025-04-01T10:30:00"}]
}
```

示例命中 ROUND 待补充和 DISCUSS 缺失，累计扣分 3.00，得分 97.00，严格模式返回 0。

## 输入契约

根为单个对象。除 sla_hours 外示例全部字段必填，每层拒绝多余键和重复键。数组可空，表示已确认无对应条目。仅提交脱敏代号。

|字段|类型与约束|
|---|---|
|id、各行 id|全局唯一字符串。ID 与编码均匹配 `[A-Z][A-Z0-9_]{0,31}`，保留 NAN、INF、INFINITY 不可用|
|sex|字符串 M、F 或 U（未知）|
|admitted_at、discharged_at|入出院时间。所有时间用同一时间基准，严格 YYYY-MM-DDTHH:MM:SS，无偏移量和小数秒|
|sla_hours|可选数字或十进制字符串，默认 24 小时，非负，整数最多四位，无多余前导零，小数最多六位，禁指数与正号，负零归零|
|rounds|对象，L1、L2、L3 分别为三个层级的记录状态|
|diagnoses|对象数组，每行 id、applies_to（上游适用标记 M、F 或 ANY）|
|allergies、medications|前者为不重复的过敏编码字符串数组，后者为对象数组，每行 id、code（同一编码体系）|
|labs|对象数组，每行 id、critical（上游危急值布尔标记）、action（处置）、order（医嘱）、handover（交接）三个记录状态|
|surgeries|对象数组，每行 id、discussion（术前讨论）、consent（知情同意）两个记录状态，仅列两项均适用的手术|
|consultations|对象数组，每行 id、requested_at（申请时间）、responded_at（响应时间或 null 表示资料待补）|

记录状态 true 表示有记录，false 表示已核实缺失，null 表示资料不足。未知项仅 WARN / PENDING，扣 0 分。不得用空数组代替未采集资料。

## 规则与边界

按表中条件逐条独立计分。拟议 / PENDING_POLICY_PARAM。

|规则|命中条件与边界|等级|每次扣分|
|---|---|---|---:|
|TIME|出院早于入院，相等或更晚通过|CRITICAL|10|
|SEX|M 与 F 相反，ANY 或一致通过，U 遇限定标记待补|CRITICAL|5|
|ALLERGY|每条用药编码与过敏编码完全相等，前缀不算|CRITICAL|10|
|ACTION|仅 critical 为 true，处置与医嘱均 false，任一 true 通过，其余待补|CRITICAL|10|
|HANDOVER|仅 critical 为 true，交接 false|WARN|3|
|ROUND|每个查房层级 false|WARN|2|
|DISCUSS|术前讨论 false|WARN|3|
|CONSENT|知情同意 false|CRITICAL|5|
|ORDER|响应早于申请，不再判超时|CRITICAL|5|
|RESPONSE|耗时秒数大于 sla_hours × 3600，非负且小于或等于时限通过，响应为 null 待补|WARN|2|

## 输出

JSON 根对象的 title、disclaimer、policy、id 分别是标题、筛查声明、拟议标记和住院代号字符串。
sla_hours 是实际使用的普通十进制小时字符串。base_score 为 "100.00"，total_deduction 为未封顶扣分之和，score 为基准减累计扣分且最低为 "0.00"。分值均为 Decimal 按 ROUND_HALF_UP 保留两位的字符串。
findings 是命中项数组，无命中为 []。每项均含以下字符串字段。

|字段|含义|
|---|---|
|rule_id|上表规则代码|
|locator|住院代号/字段，可追加行 ID 或层级及具体子字段|
|level|CRITICAL 或 WARN|
|status|DEFECT 或 PENDING|
|evidence|中文依据或待补充说明|
|deduction|该项扣分|

Markdown 显示相同摘要和证据表。工具不解析自由文本，不判定检验阈值、药物交叉反应、诊断合理性或实际执行情况。未命中仅反映输入范围，不能证明病历完整。
