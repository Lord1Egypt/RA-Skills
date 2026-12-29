---
name: escalator-commodity-pass
display_name: "大宗原料联动调价复核"
version: "1.0.0"
description: "Review monthly commodity fixings, capped price adjustments and shipment invoice variances offline."
description_zh: "按上月定盘和发布滞后核对发运开票额，隔离缺价批次。"
---
# 大宗原料联动调价复核

适用于按月度指数联动的供货合同对账。全部规则、参数和阈值均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，非最终审计结论，须由专业人员复核合同、定盘与发票。

## 使用示例

在技能目录执行，以下 JSON 可保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
Markdown 表格用行内代码显示批次 ID 和缺价原料 ID，渲染后仍能区分 `__A__` 和 `____A____`。JSON 中的 ID 原样输出。
参数或输入无效返回 1。成功生成报告默认返回 0。加 `--strict-exit` 时任一 CRITICAL 返回 2，
其余有效报告返回 0。内置演示含三种状态。

```json
{
  "base_price": 100, "lag_days": 3, "deadband": 0.02,
  "cap_up": 0.08, "cap_down": 0.05, "tolerance": 0.01,
  "materials": [
    {"id":"M","base_index":100,"coefficient":0.6},
    {"id":"N","base_index":200,"coefficient":0.2}
  ],
  "fixings": [
    {"material":"M","period":"2026-01","published":"2026-02-02","index":120},
    {"material":"N","period":"2026-01","published":"2026-02-03","index":180}
  ],
  "shipments": [
    {"id":"A","date":"2026-02-03","quantity":10,"invoiced":1080}
  ]
}
```

示例加权变动率 0.1，扣减后调价率 0.08，应付 1080 元，差异 0，返回 0。

## 输入约定

UTF-8 JSON，可带 BOM。示例内各层字段全部必填，拒绝多余或重复键。
数字或同形字符串限普通非负十进制，整数部分 1 至 18 位，无多余前导零，
小数部分如有为 1 至 8 位，负零归零。拒绝布尔、指数和非有限数。
金额单位元，比例用小数。ID 限 1 至 48 个 ASCII 字母、数字、下划线、短横线或一至鿿范围汉字。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的控制字符。
日期严格 YYYY-MM-DD，月份 YYYY-MM，日历运算须在公历 0001 至 9999 年内。

|字段|含义与边界|
|---|---|
|base_price|合同基准单价，正数|
|lag_days|月末后滞后自然日数，整数 0 至 365|
|deadband, cap_up, cap_down|免调幅度、上调上限、下调幅度上限，各为 0 至 1|
|tolerance|逐批金额容差，精确至分|
|materials|1 至 10 项，id 唯一，base_index 基期指数和 coefficient 权重均为正，权重和 ≤ 1，余量固定|
|fixings|0 至 10000 项，material 引用原料 id，与 period 组合唯一，published 晚于该月末，index 为正|
|shipments|1 至 10000 项，id 唯一，date 发运日非递减，quantity 为正，invoiced 为该批开票总额，精确至分|

## 拟议规则与边界 / PENDING_POLICY_PARAM

|步骤|判定|
|---|---|
|对期|取发运前一自然月，可用日取月末加 lag_days 与 published 较晚者。发运日早于可用日则隔离，当日及以后可用。任何一项缺价均不替补|
|加权|w = Σ coefficient × (index − base_index) / base_index|
|免调|绝对值 ≤ deadband 时为零，否则保留符号，仅取超过部分|
|限幅|低于 −cap_down 或高于 cap_up 时截至对应端点，等于端点保持|
|计价|base_price × quantity × (1 + 调价率)，整批一次 ROUND_HALF_UP 至分|
|差异|开票减应付，正为多开。绝对值 > tolerance 为 CRITICAL，等于或低于均为 OK|

## JSON 输出

- title、policy、disclaimer 为标题、规则标记与声明。checked_count、missing_count 为已核与缺价整数批数。
  net_variance 为已核差异之和，全缺价时为 null。金额和比率等十进制量输出为去尾零字符串。
- shipments 按输入顺序，每项含 id、date、period、quantity、invoiced、level、code、missing。
- 已核时 missing 为空数组，另含 weighted、adjustment（加权变动率、最终调价率，展示按 ROUND_HALF_UP 至最多 12 位小数，计算不使用展示值）、
  expected、variance（应付与差异）。状态组合为 OK / MATCH 或 CRITICAL / INVOICE_CONFLICT。
- 缺价时为 WARNING / MISSING_FIXING，省略上述四个计算字段。missing 各项含 material、reason，
  无记录为 NO_FIXING，尚不可用为 NOT_AVAILABLE 并附 available 可用日。

## 资源索引

- engine.py 提供 Python 3.10+ 标准库离线 CLI。仅支持统一币种、计量及税口径，单月单值，无修订版选择、汇率或税额换算。
- test_engine.py 使用 unittest 在同一进程内验证边界、输入、CLI 退出码及两种报告中的 ID。
