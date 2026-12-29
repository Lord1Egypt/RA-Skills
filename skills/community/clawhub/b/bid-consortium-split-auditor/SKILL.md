---
name: bid-consortium-split-auditor
display_name: "招投标联合体协议分工占比、就低资质认定、连带责任边界与分包红线合规审计器"
version: "1.0.0"
description: "Offline precheck of consortium workshares, duplicate bids, lowest specialty grades, joint liability and subcontracting."
description_zh: "投标前按结构化协议核对分工、同标段重复投标、同专业最低等级、连带责任及分包风险。"
---
# 联合体协议预审

适用于联合体投标前复核和协议修订后的复查。仅供辅助预审，不构成法律意见或最终审计结论。
全部项目门槛和授权口径均为**拟议 / PENDING_POLICY_PARAM**，须按招标文件核定，程序无隐含门槛。

## 使用示例

Python 3.10+，在技能目录运行。将下方示例另存为 UTF-8 文件 input.json，可带 BOM。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 md，
`--strict-exit` 使任一 CRITICAL 返回 2。无风险、仅 WARNING 或未启用严格模式的有效输入返回 0。
参数或输入无效返回 1，错误写入 stderr。帮助用 `-h` 或 `--help`。
演示触发 GRADE_LOW 和 NONCORE_CAP，首条命令返回 2，第二条返回 0。下例无预警，返回 0。

```json
{
  "lot": "LOT_A", "lead": "M_A", "lead_min_pct": "51.00",
  "noncore_cap_pct": 20, "joint_liability": true,
  "minimum_grades": {"BUILD": 3},
  "scopes": [
    {"id": "BASE", "specialty": "BUILD", "core": true,
     "subcontract_pct": 0, "authorized": false, "resubcontract": false},
    {"id": "INSTALL", "specialty": "BUILD", "core": false,
     "subcontract_pct": "20.00", "authorized": true, "resubcontract": false}
  ],
  "members": [
    {"id": "M_A", "share_pct": 51, "scope_ids": ["BASE"],
     "grades": {"BUILD": 4}, "solo_lots": [], "other_consortium_lots": []},
    {"id": "M_B", "share_pct": 49, "scope_ids": ["INSTALL"],
     "grades": {"BUILD": 3}, "solo_lots": ["LOT_B"], "other_consortium_lots": []}
  ]
}
```

## 输入约束

示例展示全部字段和嵌套结构，均必填，拒绝多余字段和重复键。代号匹配 `[A-Z][A-Z0-9_]{0,31}`，
禁用 NAN、INF、INFINITY。仅用脱敏代号，同一主体须统一编码。各类 ID 在各自清单内唯一。
数值用 JSON 数或普通十进制字符串，整数部分 1–3 位，小数最多两位，拒绝指数、布尔值、非有限数。
百分比为 0–100 的百分点，负零归零。Decimal 精确比较，百分比按 ROUND_HALF_UP 输出两位。

- lot 为当前标段，lead 必须引用成员。lead_min_pct 为牵头最低占比，无要求填 0。
  joint_liability 为是否具备全体成员对外连带责任条款。所有开关只接受 true 或 false。
- minimum_grades 为专业代号到最低等级的对象，键须与工作项涉及的专业集合一致。
  等级统一映射为 1–999 的整数，越大越强，须先按专业核对映射。
- scopes 为非空原子工作项数组。id 为工作项，specialty 为专业，core 表示核心工作。
  subcontract_pct 为该项分包额占合同总额的比例，所有项合计不得超过 100。
  noncore_cap_pct 为同一分母下非核心分包合计上限。authorized 表示已申报授权，仅用于核心分包判断。
  resubcontract 表示再分包，为真时分包比例须大于零。
- members 为至少两名成员的数组。id 为成员，share_pct 为正分工占比，scope_ids 为工作项代号数组。
  grades 为专业到等级的对象，只能含清单内专业，可为空。solo_lots 和 other_consortium_lots
  分别列出独立投标及另行参加其他联合体的标段代号。三个数组各自不得重复，无记录填空数组。

## 规则及边界

除 CORE_REVIEW 为 WARNING 外，下列命中均为 CRITICAL，累计列出。无效输入优先返回 1。

|检查|触发条件与代码|通过边界|
|---|---|---|
|分工|合计小于或大于 100 触发 SHARE_TOTAL，牵头低于下限触发 LEAD_LOW|合计恰为 100，牵头等于或高于下限|
|工作项|无人承担 UNASSIGNED，多人重叠 OVERLAP，成员无工作 NO_SCOPE|每项一人，每人至少一项|
|重复投标|任一另投数组含当前标段 DUPLICATE_BID，预审直接否决|只含其他标段或为空|
|专业|按实际承担成员去重取最低等级，低于门槛 GRADE_LOW，缺报 GRADE_MISSING|等于或高于门槛，单人成专业也检查|
|连带责任|条款缺失 JOINT_MISSING|申报具备|
|非核心分包|累计超过上限 NONCORE_CAP|低于或等于上限|
|核心分包|正占比未授权 CORE_UNAUTHORIZED，已报授权 CORE_REVIEW|零占比|
|再分包|任一为真 RESUBCONTRACT|全部为假|

## 输出结构

JSON 顶层对象包含以下字段，所有比例和等级均以十进制字符串输出，未知等级为 null。

- title、policy、disclaimer 为标题、拟议标识、免责声明。lot、lead、lead_min_pct、
  joint_liability、noncore_cap_pct 对应输入。shares 为成员到占比的对象，total_pct 为分工合计，
  noncore_pct 为非核心分包合计。
- scopes 保留输入工作项的全部字段，另加 owners 成员代号数组。
- specialties 按专业索引，每项有 minimum 门槛、member_grades 承担成员到等级的对象、
  effective 就低等级。无人承担或任一承担人缺报时 effective 为 null。
- alerts 为含 level、code、message 的对象数组，无预警为 []。Markdown 分列风险、分工与责任、专业等级。

## 限制与资源索引

不读取协议原文，不验证证书、授权效力、实际履约或外部投标记录。需人工确认工作项拆分、比例依据、
条款适用性及是否存在未申报转包。内部比例不能单独证明对外责任范围。

- `engine.py` 离线 CLI 和演示数据
- `test_engine.py` 边界、输入及命令行回归测试
- `SKILL.md` 参数、示例及判定口径
