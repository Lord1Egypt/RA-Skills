---
name: transfer-pricing-iqr-bench
display_name: "跨国集团关联交易转让定价（Transfer Pricing）加价率四分位区间（IQR）合规对标审计器"
version: "1.0.0"
description: "Benchmark four profit indicators, model a revenue adjustment and screen documentation thresholds."
description_zh: "用可比企业多年数据预检受测方关联交易利润水平，测算年末收入调整并提示文档门槛。"
---
# 转让定价四分位预检

适用于已完成可比性筛选的跨境关联交易年末复核。仅供税务合规辅助预检，不构成最终审计结论、预约定价安排（APA）或税务意见。
参照 OECD 转让定价指南的独立交易区间思路。区间选取、中位数或边界调整、收入口径和门槛均为**拟议 / PENDING_POLICY_PARAM**，须按适用辖区复核，不能推定存在统一法定中位数。
不执行合并抵销、汇率折算、申报或可比性分析。

## 使用示例

在技能目录执行。将下方 JSON 保存为 input.json 可复算示例。

~~~bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
~~~

--demo 与 --input 路径二选一。--format 取 md（默认）或 json。--strict-exit 使 CRITICAL 返回 2，否则成功返回 0（含仅 WARNING）。参数或输入错误返回 1，错误写入 stderr。-h 或 --help 显示帮助。

~~~json
{
  "pli": "NCP",
  "target": "median",
  "tested": {"id":"T","years":[{"year":2025,"revenue":101,"cogs":80,"opex":20,"assets":150}]},
  "comparables": [
    {"id":"A","years":[{"year":2024,"revenue":104,"cogs":80,"opex":20,"assets":150}]},
    {"id":"B","years":[{"year":2024,"revenue":108,"cogs":80,"opex":20,"assets":150}]}
  ],
  "documentation": {
    "entity_revenue":101,"group_revenue":900,
    "thresholds":{"local_file":100,"master_file":500,"cbcr":1000}
  }
}
~~~

示例 NCP 为 0.01，Q1、Q2、Q3 分别为 0.05、0.06、0.07，BELOW，收入调增 5.00 USD。本地文档和主体文档触发，严格模式退出 2。

## 输入约定

UTF-8 JSON 对象（可带 BOM），仅 target 可省略。拒绝重复键和未知字段。字段名和字符串值不得包含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后解码得到的字符也受此限制。仅用脱敏代号。

金额统一 USD，输入非负普通十进制数字或同形字符串，使用 ASCII 数字，整数部分 1 至 24 位，无多余前导零，小数最多两位。金额允许负零。年份和金额均拒绝科学计数法（含 JSON 数字和字符串）、布尔值及非有限值。

|字段|约束|
|---|---|
|pli|NCP、OM、Berry、ROA 之一，仅所选指标决定风险|
|target|median（默认）或 boundary|
|tested / comparables|单个受测对象 / 2 至 1000 个可比对象的数组|
|对象 id / years|全局唯一且区分大小写，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字 / 年度行数组|
|year|1000 至 9999 的 JSON 整数或同形四位 ASCII 数字字符串，如 `2025`、`"2025"`。不接受符号、前导零、字符串内空白或小数点（含 `2025.00` 和 `"2025.00"`）。受测单年，可比 1 至 20 年严格递增，各家可比年份序列一致且不晚于受测年|
|revenue / cogs / opex / assets|营业收入、销售成本、营业费用、年度平均经营资产。除销售成本可为零外均须正数，允许亏损|
|documentation|entity_revenue 为实体收入，group_revenue 为集团收入，另含 thresholds 对象。按适用期间独立提供|
|thresholds|local_file 对实体收入，master_file 和 cbcr 对集团收入，三个门槛均须正数，无内置法定值|

## 计算与边界

各企业先按年度求和，毛利 G = 收入 R − 销售成本 C，营业利润 P = G − 营业费用 E，资产合计 A。
四项均为分子合计除以分母合计，等价于按各自分母加权。可比企业之间等权。
各指标独立升序，零基位置 (n−1)p，p 取 0.25、0.5、0.75，按位置小数部分在线性相邻点间插值。交叉相乘判定，展示舍入不参与比较。

|条件|结果|
|---|---|
|实际值 < Q1 / > Q3|BELOW / ABOVE，CRITICAL，目标 t 取 Q2，boundary 模式分别取 Q1 / Q3|
|Q1 ≤ 实际值 ≤ Q3|IN，无调整，包括重合端点|
|收入 ≥ 对应门槛|WARNING，提示核实文档义务，低于则不提示|

固定成本、费用和资产，只调整受测方收入。正数调增，负数调减。

|指标|比率|收入调整额|
|---|---|---|
|NCP 全成本加成率|P/(C+E)|t(C+E)−P|
|OM 营业利润率|P/R|(tR−P)/(1−t)|
|Berry 比率|G/E|tE−G|
|ROA 经营资产回报率|P/A|tA−P|

调整额按分四舍五入，可能无法精确达到目标，分位展示也可能掩盖微小差异。调整后收入按分非正则报输入错误。小样本仅供演算。

## 报告输出

默认 Markdown 报告包含风险提示、年末调整、四分位区间、多年加权指标和文档预检。受测方和可比企业的代号均用行内代码显示，保留 `A` 与 `__A__` 等代号的字面差异。JSON 中的 id 保留原字符串。

### JSON 输出

- title、policy、disclaimer、currency（USD）、pli、target 为字符串。
- tested 和 comparables 保持输入对象与数组结构，各对象含 id、years（整数年份数组）、ratios（NCP、OM、Berry、ROA）。count 为可比企业整数家数。
- iqr 以四个指标名为键，各含 q1、q2、q3。position 为 BELOW、IN 或 ABOVE。target_ratio 区间内为 null，区间外为目标比率。adjustment 为带方向的收入调整额。
- documentation 以 local_file、master_file、cbcr 为键，各含 basis（entity_revenue 或 group_revenue）、revenue、threshold、triggered（布尔）。
- alerts 为数组，每条含 level（CRITICAL 或 WARNING）、code（区间外位置或文档键）、message（中文）。无提示为空数组。
- 比率为 12 位小数字符串，金额为 2 位小数字符串，均按 ROUND_HALF_UP 舍入。

## 资源索引

- engine.py 提供离线计算、内置示例与中文报告。
- test_engine.py 在同一进程内执行边界、输入校验与命令行回归测试。
