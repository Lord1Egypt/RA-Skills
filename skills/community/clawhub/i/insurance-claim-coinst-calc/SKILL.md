---
name: insurance-claim-coinst-calc
display_name: "商业保险理赔免赔额、不足额共保罚则（Coinsurance）、分项限额与多层保单赔付核算器"
version: "1.0.0"
description: "Model annual claim erosion, deductibles, coinsurance penalties and quota-share payouts."
description_zh: "用于财产、责任和网络保险逐案测算，复核不足额罚减、免赔、分项限额和分层赔款。"
---
# 商业保险赔款复核

仅供风险与理赔辅助测算，不构成保险人最终赔付决定或最终审计意见。
所有规则、默认值、示例及配置阈值均为**拟议 / PENDING_POLICY_PARAM**。使用前应核对保单及批单。

## 使用示例

在技能目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input claim.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

来源参数必须且只能出现一次。--demo 使用内置数据，--input 接受 UTF-8 JSON 文件路径或用 - 从标准输入读取。
混用两种来源、重复 --demo 或重复 --input（含相同路径、--input=路径、文件与标准输入组合）均在读取前报错，退出 1，不输出报告。
--format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。
有效输入默认退出 0。--strict-exit 遇 CRITICAL 返回 2，只有 WARN 或无预警返回 0。输入无效返回 1，错误写入标准错误。
演示触发严重缺口及限额预警。以下 claim.json 为恰好足额的案例，赔款 750.00，自留 100.00，退出 0。

```json
{
  "tiv": 1000, "coinsurance_pct": 80, "severe_gap_pct": 25,
  "deductible": {"mode": "occurrence", "amount": 100},
  "aggregate_limit": 1200,
  "perils": {"liability": {}},
  "layers": [
    {"name": "Primary", "limit": 500, "shares": {"A": 60, "B": 40}},
    {"name": "Excess1", "limit": 300, "shares": {"C": 100}}
  ],
  "claims": [
    {"id": "L1", "date": "2026-02-01", "peril": "liability", "loss": 850}
  ]
}
```

## JSON 输入

仅接受下列字段，除标注可选外均必填。禁止重复键。文件路径、JSON 键和字符串值不得含 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后解码出的控制字符同样拒绝。允许 JSON 结构间的标准空白。金额同币种，以元计。
输入数值用普通十进制数或数字字符串，非负，整数部分 1 至 16 位，金额和小时最多两位小数，百分数最多六位且不超过 100。拒绝布尔值、非有限值和科学计数法（含 JSON 数值及字符串中的指数形式）。
案件、险因及保险人标识符均须脱敏，区分大小写，以英文字母开头，仅含英文字母、数字、下划线或短横线，最长 32 字符。

|字段|约束与意义|
|---|---|
|tiv|正数，重置总价值或约定计提基数|
|coinsurance_pct / severe_gap_pct|应保比例，0 关闭罚则 / 严重缺口百分比，须为正|
|deductible|对象，mode 为 occurrence 每次或 annual 全年，amount 为固定免赔额|
|aggregate_limit|正数，全塔年度总赔偿限额|
|perils|非空险因到规则对象的映射。各规则可选 sublimit 每案分项限额（默认实保额，不得超过实保额）、tiv_pct 巨灾免赔百分比、wait_hours 等待小时（后两项默认 0）|
|layers|1 至 3 层，name 依次为 Primary、Excess1、Excess2，不得跳层。limit 为正的每案层容量，shares 为 1 至 50 个保险人到正百分数的映射，每层合计恰为 100|
|claims|1 至 1000 案。id 唯一，date 为同一自然年 YYYY-MM-DD，日期非递减，同日按输入顺序。peril 引用已配置险因，loss 为已确认属于保障范围的扣减前损失。仅当等待期为正时必须提供正数 hours，其他情况禁止提供|

## 计算次序与边界

采用 Decimal 和 ROUND_HALF_UP。应保额及缺口保留计算精度，赔付按分记账。

|条件|处理|
|---|---|
|持续小时 ≤ 等待小时 / 大于等待小时|有等待期时前者可计损失为零，后者按均匀损失率取超出时段占比并舍入到分。无等待期取全部损失|
|实保额 ≥ 应保额 / 小于应保额|实保额为各层容量之和，应保额为 tiv × coinsurance_pct ÷ 100。足额不加成，不足时用可计损失乘实保额再除应保额，舍入到分|
|正缺口占应保额比例 < / = / > 严重阈值|依次为 WARN / CRITICAL / CRITICAL，用交叉乘法比较，零缺口无预警|
|免赔|取每次固定额或年免赔余额，与按 tiv_pct 计算并舍入到分的巨灾免赔额两者中较高者。最多扣到零，实际扣额抵减年免赔余额至零|
|扣后净额 ≤ / > 可用限额|按分项限额、年度剩余额度依次封顶，仅超出时 WARN。实际赔款侵蚀年度额度|
|分层与份额|从底层起逐层填满。每层按保险人标识符升序，累计份额对应赔款舍入到分后减去前一累计值，跨层同名合并|

16 位整数上限逐项适用于输入的 limit 和显式 sublimit。省略 sublimit 时直接使用各层实保额之和，计算结果允许 17 位整数。例如两层限额分别为 9999999999999999.99 和 0.01 时，默认分项限额为 10000000000000000.00。显式传入该数值或 null 均无效。

每次事故只录一案一种险因。仅模拟连续起赔的共享年度额度，不处理跨年恢复、独立层年限额、争议责任认定、除外责任或非均匀停业损失。

## JSON 输出

金额、比例均为定点十进制字符串，记账金额固定两位。Markdown 展示风险、逐案、分层与总额对账。

- title、policy、disclaimer 分别为标题、拟议标记、辅助测算声明。
- required_limit、carried_limit、gap、severe_gap_pct 为应保额、实保额、非负缺口和严重缺口阈值。
- alerts 数组元素含 level（WARN 或 CRITICAL）、code（UNDERINSURANCE 或 LIMIT_SHORTFALL）、claim_id（保单级为 null，否则为案件标识）。
- claims 数组逐案返回 id、date、peril、loss，另含以下字段。
  - waiting_loss、penalty、deductible 为等待期扣减、共保罚减和实际免赔。annual_deductible_left 为案后年免赔余额，每次模式为 null。
  - limit_loss、aggregate_loss 分别为分项或塔容量截留、年限额截留，aggregate_left 为案后年限额余额。
  - layers 数组元素含 name、paid 和 payouts（保险人到层内赔款的映射）。案件 paid 为实际赔款，retention 为自留。
- insurer_payouts 为保险人到累计赔款的映射。其合计 total_paid 加 insured_retention（累计自留）等于 total_covered_loss（扣减前损失合计）。

## 资源索引

- engine.py 提供命令行、演示及计算。
- test_engine.py 提供规则边界、文档示例和命令行回归测试。
