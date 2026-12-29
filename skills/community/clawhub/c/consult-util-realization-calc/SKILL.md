---
name: consult-util-realization-calc
display_name: "咨询/律所/专业服务团队账单利用率（Utilization）、回款实现率与板凳成本毛利审计器"
version: "1.0.0"
description: "Audit practice capacity, fixed-fee write-offs, collections and engagement profitability offline."
description_zh: "按人员与项目核对计费工时、板凳成本、开票与回款差额、毛利和工时杠杆。"
---
# 专业服务团队经营复核

适用于咨询、法律、会计及代理团队单期经营复盘。本报告仅为内部测算辅助工具，不构成最终审计意见。

## 使用示例

在本目录执行，示例输入保存为 input.json。Python 3.10+，仅用标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，`--format json|md` 默认 md，`-h/--help` 显示帮助。
演示含 WARN 和 CRITICAL。两种报告格式使用相同的退出码。

|结果|默认退出码|启用 `--strict-exit`|输出|
|---|---|---|---|
|无预警或只有 WARN|0|0|标准输出完整报告|
|含 CRITICAL|0|2|标准输出完整报告|
|跨字段数值冲突（见下表）|1|2|仅标准错误流，标明数值冲突|
|参数、文件、JSON、结构、标识、引用、枚举或单项数值无效|1|1|仅标准错误流|

```json
{
  "policy": {"critical_pct": 70, "target_pct": 75, "write_off_pct": 15},
  "consultants": [
    {"id": "A", "role": "associate", "available_hrs": 100, "internal_hrs": 10,
     "hourly_cost": "60", "rack_rate": 125}
  ],
  "projects": [
    {"id": "F", "type": "fixed", "billed": 6800, "collected": 5100,
     "work": [{"consultant_id": "A", "hrs": 80, "agreed_rate": 100}]}
  ]
}
```

示例计费利用率 80%，生产利用率 90%，板凳成本 600，减记率 15%，开票实现率 68%，
回款实现率 75%，毛利 2000，有效时薪 85。无预警，严格模式返回 0。

## JSON 输入

UTF-8（允许 BOM），同一期间、同一币种、同一批服务及其对应开票和回款。仅接受所列字段，
拒绝重复键。所有数组长度 1 至 10000。数值可用 JSON 数字或十进制字符串，
整数部分最多 19 位，小数最多 6 位，范围 0 至 10^18，禁用指数、非有限值、布尔值及空白。
标识为 1 至 64 个英文字母、数字、基本汉字（U+4E00 至 U+9FFF）、下划线或短横线，区分大小写。
所有标识均拒绝 C0、DEL 和 C1 控制字符。

|位置|必填字段与约束|
|---|---|
|根对象|consultants 人员数组，projects 项目数组。另可传 policy 对象|
|consultants[]|id 人员唯一标识，role 为 partner 或 associate，available_hrs 正可用工时，internal_hrs 非计费生产工时，hourly_cost 全负担小时成本，rack_rate 正标准时薪|
|projects[]|id 项目唯一标识，type 为 fixed 或 hourly，billed 开票额，collected 已收款，work 计费工时数组|
|work[]|consultant_id 引用人员且项目内唯一，hrs 正工时，agreed_rate 正约定时薪且不超过标准时薪|
|policy|critical_pct、target_pct、write_off_pct 均可省略，范围 0 至 100，严重线须低于目标线|

以下约束按未舍入值检查，违反任一项即为数值冲突。遇到首个错误即停止，不生成部分报告。

|对象|必须满足的关系|
|---|---|
|生效阈值|critical_pct < target_pct|
|个人|跨项目计费工时之和 + internal_hrs ≤ available_hrs|
|工时明细|agreed_rate ≤ 该人员的 rack_rate|
|项目|collected ≤ billed ≤ 约定价值（工时乘约定时薪之和）|

固定费按实际投入乘约定参考时薪还原价值，减记仅提示可能的范围超支，原因须人工核实。
不处理跨期预收、溢价、税费、其他直接支出或时间戳。无项目投入的人员仍计入团队。

## 判定边界

默认及自定义阈值均为 **拟议 / PENDING_POLICY_PARAM**。以未舍入值交叉相乘判定。

|条件（默认值）|结果|
|---|---|
|团队计费利用率 < critical_pct（70%）|CRITICAL LOW_UTILIZATION|
|critical_pct ≤ 团队计费利用率 < target_pct（75%）|WARN LOW_UTILIZATION|
|团队计费利用率 ≥ target_pct|无利用率提示|
|fixed 减记率 > write_off_pct（15%）|CRITICAL FIXED_WRITE_OFF|
|减记率 ≤ 上限或 hourly|无减记提示|

## JSON 输出

根字段为 policy（上述三个生效阈值及 status 标记）、disclaimer（辅助工具声明）、practice（团队对象）、
consultants（人员数组）、projects（项目数组）、alerts（预警数组，无风险为空）。
JSON 中的数值以十进制字符串输出。JSON 和 Markdown 均去掉小数末尾的零，负零显示为 0。
所有 `_pct` 字段均为百分数。两种报告采用相同的精度规则。

- `policy` 中的 `critical_pct`、`target_pct`、`write_off_pct` 保留生效阈值的输入精度，最多六位小数。
- 计算得出的百分数、合伙人/助理工时比和有效时薪按 `ROUND_HALF_UP` 舍入至最多四位小数。
  分母为零时 JSON 返回 `null`，Markdown 显示 —。金额和工时的乘加结果保留完整精度。
- 预警判定使用未舍入值。例如，示例中的固定费减记上限若改为 `15.000001`，
  `policy.write_off_pct` 输出 `"15.000001"`，`projects[0].write_off_pct` 仍为 `"15"`，无减记预警。

Markdown 的团队汇总行标为 `【团队合计】`，括号不在标识字符集内。人员 ID `团队合计` 原样显示。
Markdown 在风险提示和表格中用行内代码显示含下划线的项目或人员 ID，保留每个下划线。
例如，`____F____` 与 `__F__` 渲染后仍可区分。JSON 中的标识始终保留输入原值。

- practice 与 consultants[] 共用 available_hrs、billable_hrs（项目工时和）、internal_hrs、
  productive_hrs（计费加内部）、bench_hrs（可用减生产）、bench_cost（逐人板凳工时乘小时成本再合计）、
  utilization_pct（计费/可用）、productive_pct（生产/可用）。团队按合计工时相除，个人另含 id、role。
- projects[] 含 id、type、partner_hrs、associate_hrs、partner_to_associate（合伙人/助理工时比），
  standard（工时乘标准时薪之和）、agreed（工时乘约定时薪之和）、discount（标准减约定）、
  billed、write_off（约定减开票）、write_off_pct（减记/约定）、collected、outstanding（开票减回款）、
  billing_pct（开票/标准）、collection_pct（回款/开票）、direct_cost（项目工时乘个人小时成本之和）、
  gross_profit（开票减直接成本）、gross_margin_pct（毛利/开票）、ehr（开票/项目总工时）。
  项目毛利未分摊板凳和内部工时成本。
- alerts[] 含 level、code（见边界表）和 project_id（团队预警为 null）。

## 资源索引

- `engine.py` 提供命令行、脱敏演示及双格式报告。
- `test_engine.py` 覆盖边界、输入冲突与命令行行为。
- `SKILL.md` 说明输入输出和计算口径。
