---
name: research-grant-budget-audit
display_name: "高校/科研纵向课题经费间接费上限、设备费占比、劳务费合规与预算执行进度审计器"
version: "1.0.0"
description: "Check tiered indirect costs or MTDC, eligibility, concurrent effort, transfers and grant pacing."
description_zh: "按资助方参数预审单课题预算与累计台账，识别超限、跨课题投入冲突及结题风险。"
---
# 高校与科研纵向课题经费预审

适用于预算申报、科目调剂、中期检查和结题前复核。仅供科研管理辅助预审，不构成最终审计结论。
全部默认和自定义政策参数均为 **拟议 / PENDING_POLICY_PARAM**，须依据资助协议确认，不能视为普遍法定标准。

## 使用示例

在技能目录执行，输入文件名由调用方指定。默认输出中文 Markdown。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input grant.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一，路径为 `-` 时读取标准输入。
`--format json|md` 选择格式，`-h/--help` 查看帮助。有效输入默认退出 0。
加 `--strict-exit` 后有 CRITICAL 退出 2，无风险或仅 WARN 退出 0。输入或参数错误写 stderr 并退出 1。
演示含并行投入和间接预算超限、中期执行不足。下例 grant.json 在中点恰好执行 50%，人员 P 的投入峰值为 100.00%，无告警。

```json
{
  "grant": "A", "start": "2026-01-01", "end": "2026-01-11", "as_of": "2026-01-06",
  "indirect_budget": "240", "indirect_charged": "120",
  "lines": [
    {"id":"E","kind":"equipment","original":200,"budget":200,"spent":100,"encumbered":0},
    {"id":"L","kind":"labor","person":"P","original":800,"budget":800,"spent":300,"encumbered":100}
  ],
  "efforts": [
    {"person":"P","grant":"A","role":"assistant","start":"2026-01-01","end":"2026-01-11","pct":60},
    {"person":"P","grant":"B","start":"2026-01-03","end":"2026-01-08","pct":40}
  ],
  "policy": {"equipment_pct":40,"variance_pct":10}
}
```

## 输入契约

UTF-8 JSON 对象，允许 BOM。除注明可选外均必填，拒绝重复键、未知字段及布尔数值。
金额统一币种和单位，范围 0 至 10 的 15 次方，最多两位小数。百分数 0 至 100，最多六位小数，30 表示 30%。
数值可用普通十进制数或对应字符串，两者均拒绝指数记法。字段名及字符串值不得含控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的控制字符。匿名代码匹配 `[A-Z][A-Z0-9_]{0,31}`。数组最多 10000 项。

- 根字段 grant 为课题代码。start、end、as_of 为 YYYY-MM-DD，开始早于结束，审计日在两者之间（含端点）。
- indirect_budget、indirect_charged 分别为间接预算、累计已列支间接费。
- lines 为非空直接费数组。每行 id 为唯一代码，original、budget、spent、encumbered 分别为原预算、现预算、累计实付、尚未支付且未计入实付的承诺。现预算合计须为正。
- kind 精确取 equipment（仅设备购置）、labor、stipend、materials、travel、services、other、entertainment、penalty、unallowable。仅 labor 和 stipend 必填 person 代码，须有本课题投入记录，其他科目禁止填。
- efforts 可为空。每行 person、grant 为代码，组合唯一。start、end 按左闭右开日期区间，start < end，pct 为区间恒定投入且大于零。本课题区间须在项目内，必填 role，枚举 student、assistant、employee、external。外部课题禁止 role，人员须在本课题登记。
- policy 为可选对象，以下字段均可选。equipment_pct 默认 40，variance_pct 默认 10。
- prohibited 为额外禁列 kind 数组，默认 entertainment、penalty。labor_roles 默认 assistant、student、external，stipend_roles 默认 student，均为角色数组。三个数组独立覆盖默认值，可空且各自不得重复。
- tiers 为非空分档数组，每项含 up_to（累计金额上界，正且严格递增，唯末档须为 null）及 rate_pct。默认上界依次为 5000000、10000000、null，费率依次为 30、25、20。
- 或在 policy 中同时设置 mtdc_base 和 mtdc_rate_pct，例如 `{"mtdc_base":700,"mtdc_rate_pct":35}`。与 tiers 互斥。调用方须核实其他扣除项，基数不得超过 direct_minus_equip。

## 规则与边界

|检查|判定及告警代码|
|---|---|
|间接费|现直接费减设备购置后逐段计费，仅超出上界部分进入下一档，或按 MTDC 基数乘费率。精确费用汇总后四舍五入至分。预算、已列支分别严格大于上限触发 INDIRECT_BUDGET、INDIRECT_CHARGED|
|设备|设备购置现预算占直接费现预算比例严格超过 equipment_pct 触发 EQUIPMENT|
|调剂|每行绝对变动额严格超过原预算乘 variance_pct 触发 REALLOCATION，原额零且新增也触发。直接费总额不守恒触发 TOTAL_CONFLICT|
|科目和资格|现预算、实付、承诺任一非零时，unallowable 或禁列科目触发 PROHIBITED，劳务或助学金角色不符触发 INELIGIBLE|
|人员|按每人全部提交区间的同日净变动计算并行峰值，未舍入峰值严格超过 100% 触发 EFFORT，相接不重叠|
|中期|已过天数占总天数 ≥ 50% 且占用低于总预算 50% 触发 UNDERSPEND（唯一 WARN，其余均为 CRITICAL）|
|结题|占用或按时间进度线性外推的占用严格超过总预算触发 OVERRUN。首日仅检查实际占用|

## JSON 输出

JSON 数值均为无指数十进制字符串。JSON 和 Markdown 中的计算比例（设备占比、调剂幅度、投入峰值、时间进度、执行率及预计结题占用率）和间接费上限均按 ROUND_HALF_UP 保留两位小数。政策阈值和计费费率不作两位舍入。人员投入按未舍入峰值判断，其他比例按未舍入交叉乘积判断。

- grant、start、end、as_of 同输入，disclaimer 为辅助预审声明。policy 返回生效参数及 status（拟议 / PENDING_POLICY_PARAM）、mode（tiered 或 MTDC），仅含对应模式字段，另含固定 midpoint_pct、minimum_burn_pct（均 50）、effort_pct、overrun_pct（均 100）。
- lines 每项含 id、kind、original、budget、spent、encumbered、variance_pct（绝对调剂百分比，原额零为 null）。effort_peaks_pct 将人员代码映射到投入峰值。例如 99.995001%、100% 和 100.000001% 均显示为 `"100.00"`，仅最后一种触发 EFFORT。
- direct、equipment、equipment_pct、direct_minus_equip 为现直接费、设备购置额、设备占比和扣除后金额。bands 为实际计算分段，每项含 base、rate_pct、exact_fee（未舍入费用），零基数也列首档。
- indirect_cap 为间接上限，indirect_budget、indirect_charged 同输入。total_budget 为 direct 加 indirect_budget，spent 为直接实付加 indirect_charged，encumbered 为直接费未付承诺合计，used 为 spent 加 encumbered。
- elapsed_pct 为时间进度，burn_pct 为 used 占总预算百分比，projected_pct 为执行率除以已过时间比例（首日 null）。alerts 数组每项含 level、code、message，无风险为空数组。

仅检查提交的汇总快照，不核验票据、岗位证明或未报课题。线性外推可能受集中采购影响，告警需人工复核。

## 资源索引

- `engine.py` 提供离线 CLI、内置演示与两种报告。
- `test_engine.py` 覆盖边界、异常输入和命令行入口退出码，在同一进程内运行。
