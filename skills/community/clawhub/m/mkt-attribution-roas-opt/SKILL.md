---
name: mkt-attribution-roas-opt
display_name: "多触点营销归因（首次/末次/线性/时间衰减/U型）、渠道 ROAS/CAC 与预算重分配优化器"
version: "1.0.0"
description: "Reconcile five attribution models, audit channel efficiency and simulate capped spend transfers offline."
description_zh: "从脱敏转化路径归因到触点与渠道，核对收入和转化份额，比较首末触贡献并模拟预算调拨。"
---
# 多触点营销归因与预算模拟

适用于同币种、同统计期的投放复盘。仅为辅助工具，不构成最终审计或投放承诺。
仅使用 Python 3.10+ 标准库，本地离线执行。请只输入脱敏标识。

## 使用示例

在仓库根目录执行，第三条命令读取下方保存为 input.json 的数据。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。可选 `--format json|md` 默认 json。
有效报告默认退出 0。加 `--strict-exit` 后，任一模型出现 CRITICAL 退出 2，无异常或仅 WARN 退出 0。
参数、文件或输入错误退出 1，错误写入标准错误。上述三条命令依次退出 2、0、0。

```json
{
  "channels": [{"id":"A","spend":"100"},{"id":"B","spend":"80"}],
  "policy": {"model":"linear","half_life_days":"7","margin":"0.5","shift_cap":"0.1","roas_floor":"1","cac_ceiling":"200"},
  "conversions": [
    {"id":"C1","at":"2026-04-08T10:00:00Z","revenue":"240","touches":[
      {"id":"T1","channel":"A","at":"2026-04-01T10:00:00Z"},
      {"id":"T2","channel":"B","at":"2026-04-08T10:00:00Z"}]},
    {"id":"C2","at":"2026-04-09T10:00:00Z","revenue":"120","touches":[
      {"id":"T3","channel":"A","at":"2026-04-09T09:00:00Z"}]},
    {"id":"C3","at":"2026-04-10T10:00:00Z","revenue":"240","touches":[
      {"id":"T4","channel":"B","at":"2026-04-10T09:00:00Z"}]}
  ]
}
```

示例总收入 600.00，总支出 180.00。线性 ROAS 分别为 2.4、4.5，A 向 B 调拨 8.00，预计收入增量 16.80。

## JSON 输入

UTF-8 对象，除 policy 及其子字段均可省略外，其余字段必填。禁止多余字段和重复键。
数值接受普通十进制 JSON 数字或数字字符串，非负，整数部分最多 12 位，金额最多 2 位小数，参数最多 6 位。
不接受布尔、非有限值或科学计数法（包括 JSON 数字和数字字符串）。负零归零。
字符串字段不允许 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码出的控制字符。
ID 区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`，
渠道、转化、触点三类 id 各自在全文件唯一。

|字段|结构与边界|
|---|---|
|channels|1 至 1000 个 {id, spend}，包括未获转化的渠道|
|conversions|1 至 10000 个 {id, at, revenue, touches}，每条视为一次新客转化|
|touches|每条路径 1 至 1000 个 {id, channel, at}，channel 引用渠道 id，可重复出现|
|at|UTC 有效日历时间 YYYY-MM-DDTHH:MM:SSZ，路径内非递减且不晚于转化，同秒按数组顺序|

所有 policy 参数及默认值均为 **拟议 / PENDING_POLICY_PARAM**，无行业强制含义。

|参数|默认值|边界及用途|
|---|---|---|
|model|linear|仅选择预算模型，允许 first、last、linear、decay、u|
|half_life_days|7|半衰期天数，严格大于 0|
|margin|1|毛利率，闭区间 [0,1]，默认未扣成本|
|shift_cap|0.10|每渠道相对原支出的调整比例上限，闭区间 [0,1]|
|roas_floor|1|非负，ROAS 小于下限触发 LOW_ROAS，等于或大于通过|
|cac_ceiling|200|非负，CAC 大于上限触发 HIGH_CAC，等于或小于通过|

## 规则与边界

- first 全归首次，last 全归末次，linear 等分。u 单触全归，双触平分，三触以上首尾各 40%，中间平分 20%。
- decay 权重为 `2 ** (−距末触秒数 / (half_life_days × 86400))`。整倍半衰期直接计算 2 的整数次幂。
  以末触为基准可避免全部权重下溢，归一化与按转化时刻计算等价。
- 归因常规计算使用 64 位有效数字的 Decimal 上下文。按触点顺序累计权重占比，累计应得额 ROUND_HALF_UP 后相邻作差。
  金额到分，份额和比率到 12 位。逐笔与每模型汇总均核对收入及份额，差额非零分别报 PATH_MISMATCH、TOTAL_MISMATCH。
  例如收入 0.05、距末触分别为 3、3、0 个半衰期时，权重为 0.125、0.125、1，首触应得 0.005，三笔依次分得 0.01、0.00、0.04。
- decay 累计金额或份额的近似值与舍入中点的绝对距离小于 `10^-40` 时（含距离为零），从原始时间重新核对中点两侧。
  设整笔总单位数为 N（金额按分、份额按万亿分之一计），中点下档单位数为 L。
  仅当 `2 × N × 前缀权重 ≥ (2 × L + 1) × 总权重` 时进位。金额直接按权重分配，不使用已舍入的份额。
  按距末触秒数除以半衰期秒数的余数分组，从整倍数不超过 256 的项开始，用 2 的幂缩放后精确累加组内整数系数。
  跨组比较时计入余数对应的衰减因子，若计算误差与未计入项的上界仍可能改变方向，则将整倍数范围翻倍并提高精度。
  各组系数均抵消时，剩余更早触点只会增加前缀一侧的净值，因此仍进位。
  例如收入 0.03、距末触从 220 到 0 个半衰期各一触，前 220 触权重合计为 `1 − 2^-220`，累计收入略低于 0.015，得 0.01。
  在最早时刻再加一触，末触之前的累计收入恰为 0.015，得 0.02。
  例如收入 0.07、距末触分别为 1.5、1.5、1、1、0.5、0 个半衰期时，前四触合计恰占一半，
  累计 0.035 舍入为 0.04，六触依次分得 0.01、0.00、0.01、0.02、0.01、0.02。
- 五模型独立判断，按交叉乘积比较，展示舍入不影响告警。ROAS = 归因收入 / 支出，
  CPA = CAC = 支出 / 归因份额，毛利回收比 = 归因收入 × margin / 支出。MER = 原始总收入 / 全渠道总支出。
  分母为零输出 null（Markdown 为 —）。正支出零份额报 NO_CREDIT，仍检查 ROAS。
  零支出只报 ZERO_SPEND（WARN）。其余告警均为 CRITICAL。
- 正支出渠道按首次减末次 ROAS 降序排列，正差为潜在助攻，同差按 ID 升序。
  按选定模型 ROAS 升序、同值 ID 升序，从两端向内调拨，仅从低到高，等值停止。
  双方各自累计调整不超过原支出乘 shift_cap 向下取整到分，保持总支出不变。
  预计收入增量等于各调拨额乘对应 ROAS 差之和。计算时按渠道汇总净调拨额，以扩展精度的 Decimal
  通分累加 `(新支出 − 原支出) × 归因收入 / 原支出`，仅在汇总后相除并按 ROUND_HALF_UP 舍入到分。
  例如两渠道各支出 30.00，收入分别为 30.00 和 30.55，前者向后者调拨 3.00，增量 0.055 显示为 0.06。
  假设历史回报率保持不变，未建模饱和、因果增量或复购。
  归因结果依赖输入路径完整性，极小权重可舍入为零。模拟不执行投放。

## 输出结构

JSON 中数值均为定点字符串，参数保留输入的小数精度。Markdown 汇总参数、模型、告警、排名和模拟，逐触点明细见 JSON。

|字段|内容|
|---|---|
|title, policy_tag, disclaimer, policy|标题、拟议标记、辅助工具声明、补齐默认值的六个参数|
|total_revenue, total_spend, mer|总收入、总支出、综合营销效率|
|conversions[]|{id, at, revenue, touches}，touches[] 为 {id, channel, at, attribution}|
|attribution|五个模型键各对应 {revenue, credit}，即该触点收入与转化份额|
|models|同五个模型键各对应 {revenue_variance, credit_variance, channels}，差额为归因合计减原值|
|models 下的 channels|渠道 ID 映射到 {spend, revenue, credit, roas, cac, cpa, payback_ratio}|
|advisor.ranking[]|{channel, first_minus_last, assist}，assist 为布尔值|
|advisor.moves[]|{source, target, amount}，依次为调出、调入渠道及金额|
|advisor.new_spend, advisor.estimated_revenue_gain|渠道 ID 到新预算的映射、预计收入增量|
|alerts[]|{level, model, code}，渠道告警另含 channel，逐笔对账错误另含 conversion|

## 资源索引

- `engine.py` 提供 CLI、内置演示和计算函数 calculate。
- `test_engine.py` 覆盖规则边界、示例、输入验证与 CLI 退出码。
