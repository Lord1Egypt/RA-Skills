---
name: carbon-vintage-surrender
display_name: "碳配额跨期履约与过期损失"
version: "1.0.0"
description: "Allocate eligible carbon lots by expiry and quantify shortfalls and unused expiry losses."
description_zh: "按到期日模拟跨年度配额扣减，核对吨数缺口和过期成本。"
---
# 碳配额跨期履约与过期损失

适用于配额台账复核、跨期履约预演和过期损失估算。资格、日期及风险阈值均为**拟议 / PENDING_POLICY_PARAM**。
仅为辅助测算工具，不构成最终审计或履约认定。请使用脱敏 ID。

## 使用示例

Python 3.10+，仅用标准库。在技能目录下将下列内容保存为 UTF-8 的 `input.json`。

```json
{
  "cutoff": "2026-06-30",
  "obligations": [
    {"obligation_id":"D1","due_date":"2025-06-30","year":2024,"tonnes":80},
    {"obligation_id":"D2","due_date":"2026-06-30","year":2025,"tonnes":50}
  ],
  "lots": [
    {"lot_id":"A","valid_from":"2025-01-01","valid_to":"2025-12-31","eligible_years":[2024],"tonnes":90,"cost_per_tonne":"62.75"},
    {"lot_id":"B","valid_from":"2025-02-01","valid_to":"2026-06-30","eligible_years":[2024,2025],"tonnes":45,"cost_per_tonne":"68.32"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json
python -X utf8 engine.py --input input.json --format md --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例与内置演示相同。D1 扣 A 的 80 吨，余 10 吨过期，损失 627.50 元。D2 扣 B 的 45 吨，缺 5 吨。
`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
正常输出返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 仍为 0。
文件、参数或数据错误返回 1，诊断写入标准错误。

## 输入约定

示例各层字段全部必填，禁止多余字段、重复键。日期为有效公历 YYYY-MM-DD。

- 根对象含截止日 cutoff、义务数组 obligations、批次数组 lots。两个数组均可为空。
- 义务含 obligation_id、到期日 due_date、履约年度 year、应缴吨数 tonnes。
- 批次含 lot_id、有效起止日 valid_from 和 valid_to、非空且去重的适用年度数组 eligible_years、
  初始吨数 tonnes、单位成本 cost_per_tonne（元/吨）。起日不得晚于止日。
- ID 为同类唯一的非空字符串，区分大小写，禁止首尾空白、C0、DEL、C1、行段分隔符及孤立代理码。
- 数值为非负普通十进制 JSON 数字或数字字符串，整数部分最多 60 位、小数最多 30 位。
  可带负号的零归零。拒绝布尔、指数、非有限值、加号及空白。年度须为 1 至 9999 的整数值。

## 判定与边界

|比较项|小于|等于|大于|
|---|---|---|---|
|到期日与截止日|执行|执行|延期列示|
|到期日与起日|不可用|可用|再核止日|
|到期日与止日|再核起日|可用|不可用|
|止日与截止日|计过期余量|先履约后计过期|不计过期|
|合格库存与应缴量|缺口 CRITICAL|刚好满足|余量保留|

按 due_date、obligation_id 升序执行。仅当 year 在 eligible_years 内且当日有效时，
按 valid_to、lot_id 升序逐批扣减至足额或耗尽。ID 按 Unicode 码点排序。
不提前履约、不事后补足、不优化全局成本。缺口大于零即告警，过期余量大于零即 WARNING，即使单价为零。
Decimal 精确扣减，过期损失为过期吨数乘单价。批次及总额各自按 ROUND_HALF_UP 到分，
总额先汇总原值，可能与展示的批次金额之和有尾差。

## JSON 输出

- 根对象的 title、policy、disclaimer、cutoff 为标题、拟议标记、辅助工具声明、截止日字符串。
- obligations 为已处理义务数组，含输入义务四字段及 allocations（按扣减顺序的 lot_id、tonnes 对象数组）
  和 uncovered_tonnes（缺口）。deferred 为未到期义务数组，仅含输入义务四字段。
- lots 为批次数组，每项含 lot_id、valid_to、unused_tonnes（全部未用，含过期和未生效）、
  expired_tonnes（其中过期）、cost_per_tonne、expired_cost（过期损失）。
- 根对象另含合计 uncovered_tonnes、expired_tonnes、expired_cost。
- alerts 为数组，缺口项含 level=CRITICAL、code=UNCOVERED、obligation_id，
  过期项含 level=WARNING、code=EXPIRED_UNUSED、lot_id。无告警时为空数组。
- year 为 JSON 整数，吨数及单价为去小数尾零的十进制字符串，损失为固定两位小数的元字符串。

## 资源索引

- `engine.py` 提供 CLI、内置演示和中文 Markdown 报告。
- `test_engine.py` 覆盖分配、精度、输入校验、文档示例和退出码。
