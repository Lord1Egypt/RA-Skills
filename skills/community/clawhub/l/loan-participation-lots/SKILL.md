---
name: loan-participation-lots
display_name: "银团贷款转让利息切分"
version: "1.0.0"
description: "Apply dated transfers before Actual/360 accrual and reconcile rounded lender interest."
description_zh: "按日更新银团贷款份额，分配利息并核对全期尾差和份额冲突。"
---
# 银团贷款转让利息切分

用于转让交割、逐日计息和期末对账。仅作辅助测算，须人工复核，不构成最终审计意见。
政策参数标记为 **拟议 / PENDING_POLICY_PARAM**。无可调容差，不推断合同条款或自动派发尾差。

## 使用示例

在技能目录下使用 Python 3.10+。将下方 JSON 保存为 `input.json`。

```json
{
  "lenders": [{"id":"A","share":"0.6"},{"id":"B","share":"0.4"}],
  "transfers": [{"id":"T1","date":"2026-03-02","from":"A","to":"B","share":"0.1"}],
  "daily": [
    {"date":"2026-03-01","principal":"3600000","annual_rate":"0.045"},
    {"date":"2026-03-02","principal":"3600000","annual_rate":"0.04"}
  ]
}
```

```text
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例首日 A、B 分得 270.00、180.00 元，次日各 200.00 元。全期分别为 470.00、380.00 元，
整笔与贷款人合计均为 850.00 元，差额 0.00 元，无预警。
内置演示另含超额转出，严格模式返回 2。

- `--demo` 与 `--input PATH` 必选其一。`--input -` 和 `--input=-` 均读取标准输入。
  文件和标准输入均接受 UTF-8 JSON，可带一个开头的 UTF-8 BOM（EF BB BF）。
- `--format json|md` 默认 md。帮助用 `-h` 或 `--help`。
- 输入或参数错误返回 1，错误写入标准错误流。成功生成报告默认返回 0。
  启用 `--strict-exit` 后，有 CRITICAL 返回 2，其余仍为 0。

## JSON 输入

顶层对象仅含下表三个数组。所有字段必填，拒绝多余字段和重复键。

|数组|元素字段与约束|
|---|---|
|lenders|非空。id 为贷款人标识，share 为期初份额，允许零份额受让人|
|transfers|可空。id 为转让标识，date 为生效日，from、to 为不同的已登记贷款人标识，share 为整笔贷款中转让的绝对份额|
|daily|非空。date 为计息日，principal 为本金（元），annual_rate 为年利率，均用当日值|

- 标识为字符串，包含 1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字。
  两类 id 分别唯一，区分大小写。请仅用脱敏代号。字段名和字符串值均不允许控制字符
  （U+0000 至 U+001F、U+007F 至 U+009F），包括通过 JSON 转义写入的控制字符。
- 日期字符串为 YYYY-MM-DD，逐日连续递增，首尾均计息。转让日期须在期内且非递减，同日按数组顺序生效。
- 数值可用 JSON 数字或十进制字符串，整数部分必有，小数点后如有小数须至少一位，
  整数和小数部分各最多 36 位 ASCII 数字，仅可带前置负号。数字与数字字符串均拒绝科学计数法。
  拒绝布尔、含空白的数值字符串及非有限值。
  比例以 1 为整体，4% 输入 0.04。

## 计算规则与边界

|检查项|小于|等于|大于|
|---|---|---|---|
|贷款人份额对 0|CRITICAL NEGATIVE_SHARE|允许|检查合计|
|初始合计对 1|CRITICAL NONUNIT_TOTAL|通过|CRITICAL NONUNIT_TOTAL|
|转让量对 0|输入错误|输入错误|最多 1，超过为输入错误|
|本金、年利率对 0|输入错误|零利息|按公式计息|
|无冲突时差额对 0|WARNING ROUNDING_RESIDUAL|无提示|WARNING ROUNDING_RESIDUAL|

期初检查全部份额。每天先逐笔等额扣增，检查转出方，即使日内补回也保留冲突。转让不改变合计。
每日整笔利息为本金 × 年利率 ÷ 360，贷款人利息再乘当日生效份额。
累计各自分子后统一除以 360，以 Decimal ROUND_HALF_UP 舍入到分。日展示值不参与累计。
份额冲突时仍按原值展示诊断结果，差额可能含份额错误，不可结算。仅支持单币种、非负利率和简单计息。

## Markdown 输出（默认）

报告依次展示复核声明与政策标记、风险提示、逐日计息、全期对账。逐日表按日期和贷款人各列一行，
同一天的「当日转让」列重复展示当天总笔数和按生效顺序排列的转让标识，不能跨贷款人累加笔数。
无转让时显示 `0 笔`，有一笔标识为「无」的转让时，单元格的 Markdown 源文为 `` 1 笔 `无` ``。
两张表的贷款人标识及逐日表的每个转让标识均用行内代码原样显示，保留 `__A__` 等标识中的下划线。
风险提示中的说明也按行内代码显示。

## JSON 输出

- 顶层 title、policy、disclaimer 为标题、政策标记及复核声明。share_total 为份额合计。
- daily 数组每项含 date、principal、annual_rate、transfer_ids（当日生效的转让标识数组）、
  facility_interest（当日整笔利息）、allocations（每项含 id、share、interest，分别为贷款人、当日生效份额、当日利息）。
- lenders 数组每项含 id、closing_share、interest，依次为贷款人、期末份额、全期利息。
- facility_interest 为全期整笔利息，lender_total 为各贷款人全期舍入利息之和，
  residual = facility_interest − lender_total，保留正负号。
- alerts 为数组，每项含 level（CRITICAL 或 WARNING）、code（见边界表）、message（中文说明），无提示为空数组。
- 所有标量均为字符串。利息、合计金额及差额固定两位小数，本金、比例去除小数末尾零。

## 资源索引

- `engine.py` 提供离线 CLI、演示与报告。
- `test_engine.py` 在同一进程内覆盖规则、CLI 和文档示例。
