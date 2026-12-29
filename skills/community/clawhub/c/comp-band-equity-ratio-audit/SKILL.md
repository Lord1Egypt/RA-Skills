---
name: comp-band-equity-ratio-audit
display_name: "企业薪酬宽带渗透率（Compa-Ratio）、薪资倒挂（Pay Compression）与同岗同酬公平性审计器"
version: "1.0.1"
description: "Audit base pay against grade bands, detect pay inversions and screen demographic pay gaps."
description_zh: "按职级与部门复核基本工资、补差预算、直属及新老员工倒挂与群组薪酬差距。"
---
# 薪酬宽带与公平性辅助审计

适用于调薪前排查、薪带校准和同岗同酬线索复核。仅作人力资源辅助筛查，不构成最终审计或歧视认定。
使用同一快照、同工时口径、同一计薪周期的脱敏基本工资（元）。不处理个税、社保或奖金。
全部薪带、封顶规则与默认及自定义阈值均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录使用 Python 3.10+。将下方 JSON 保存为 case.json。

~~~bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
~~~

必选且仅选 `--demo` 或 `--input <path.json>`。可选 `--format json|md`（默认 md）及 `--strict-exit`。
成功默认退出 0，严格模式有 CRITICAL 时退出 2，仅 WARN 或无警报仍为 0。参数或数据无效退出 1，错误写入标准错误。
演示包含五类警报，补差 500.00 元。下例补差 100.01 元，严格模式退出 2。

~~~json
{
  "bands": [
    {"grade":"G1","band_min":8000,"grade_midpoint":10000,"band_max":12000}
  ],
  "employees": [
    {"id":"E1","grade":"G1","department":"D1","performance":"P1","group":"A","base_salary":"7899.99","tenure_months":36},
    {"id":"E2","grade":"G1","department":"D1","performance":"P1","group":"B","base_salary":10000,"tenure_months":6,"manager_id":"E1"}
  ],
  "thresholds": {"peer_factor":"1.10"}
}
~~~

## 输入约定

UTF-8 JSON 对象，可带 BOM。禁止重复键、未知字段和 null。字段名和字符串值均不得包含 C0（U+0000–001F）、DEL（U+007F）或 C1（U+0080–009F）控制字符，转义后解码得到的字符也受此限。JSON 结构间的标准空白允许保留。

代码区分大小写，完整匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`。NaN、Inf、Infinity 的所有大小写形式均不可用作代码。

数值接受普通 JSON 数字或十进制字符串，两者均禁止指数、布尔值和非有限数。

- 数值字符串完整匹配 `-?[0-9]{1,12}(?:\.[0-9]{1,6})?`。整数部分限 1–12 位 ASCII 数字，前导零也占位。禁止空白和加号。示例中将基本工资改为 `"000000007899.99"` 时预算仍为 100.01 元，严格模式退出 2。再加一个前导零成为 `"0000000007899.99"` 时格式错误，退出 1。
- 无引号的 JSON 数字还须遵守 JSON 语法，整数部分除单个 0 外不能以 0 开头。数字记号最长 20 个字符（含负号和小数点）。
- 两种写法都按下方字段范围和小数位数校验，末尾的零也计入小数位数。整数不得有小数点。负值无效，负零按零处理，仅在允许零且精度合规时接受。

- bands 和 employees 必填，各为 1–2000 个对象的数组。
- bands 每项必填唯一职级代码 grade 和金额 band_min、grade_midpoint、band_max，三者严格递增。使用给定中点。
- employees 每项必填唯一员工代码 id、已定义 grade、部门 department、绩效 performance、人口群组 group（均为代码）、基本工资 base_salary 和整数司龄 tenure_months（0–720 月）。
- 可选 manager_id 引用本批员工 id，无主管时省略。禁止自指和环路。所有金额为正，最多 999999999999.99 元，最多两位小数。
- 可选 thresholds 对象可覆写下表任意字段。月数与人数为整数，其余最多六位小数。比率 1 表示 100%。

|拟议字段|默认|范围与边界|
|---|---|---|
|low / high|0.8 / 1.2|0 < low < 1 < high ≤ 10，等于边界不触发比率警报|
|manager_factor / peer_factor|1 / 1.1|各 1–10，严格超过倍数才触发|
|recent_months / veteran_months|12 / 24|0 ≤ 新人月数上界 < 资深月数下界 ≤ 720，两端均含|
|gap|0.1|开区间 (0,1)，差距达到即满足幅度条件|
|alpha|0.05|开区间 (0,1)，双侧概率小于或等于即满足检验条件|
|min_group|5|2–1000，每组至少该人数|

## 判定与限制

- compa_ratio = 基本工资 / 中点。range_penetration = (基本工资 − 下限) / (上限 − 下限)，允许负值和大于 1。
- 低于下限或中点比率 < low 触发 CRITICAL GREEN_CIRCLE。超过上限或比率 > high 触发 WARN RED_CIRCLE。等于带边界时仍独立检查比率。top_up 取下限减工资与零的较大值。
- 直属下级工资 > 主管工资 × manager_factor 触发 WARN MANAGER_INVERSION。新人逐一对比同职级同绩效资深员工，工资 > 对方工资 × peer_factor 触发 WARN PEER_INVERSION，允许跨部门。
- 比较层包括总体、各职级和各职级内的各部门。按员工输入顺序首次遇到某层时登记，同一员工依次登记总体、职级、职级内部门。按登记顺序输出各层，层内按群组代码 ASCII 升序两两比较，只输出实际共存的组对。职级控制采用分层，不合成单一调整比值。
- 任一指标（均值或中位数）满足 1 − 较低值 / 较高值 ≥ gap 即 material。偶数样本中位数取中间两项平均。
- 样本充足时按两组合并中位数划分工资高于和不高于两类，对群组与工资类别的列联表做双侧 Fisher 精确检验。固定边际，累加概率不超过观测表的各表概率。
- 幅度与检验条件同时满足触发 WARN EQUITY_GAP，消息引用从 1 开始的公平性行号。检验假设观测独立，衡量高薪占比关联，不能直接证明均值或中位数差异。多重比较未校正，重复分层信号可能来自同一批员工。
- 仍需人工核实具体岗位、工时、司龄和绩效等差异。小组结果注意限制访问。无警报不能证明薪酬公平。

## 输出约定

JSON 根对象含 title、policy、disclaimer（字符串）、thresholds（全部生效参数的十进制字符串）、budget（top_up 合计）和以下数组。Markdown 展示相同口径。

|数组|每项字段|
|---|---|
|employees|id、grade、department、base_salary、compa_ratio、range_penetration、top_up，按输入顺序|
|equity|grade、department（未分层维度为 null）、group_a、group_b、n_a、n_b（整数人数）、mean_ratio、median_ratio（均为 A 除以 B）、material（布尔）、p_value、status|
|alerts|level（CRITICAL 或 WARN）、code（见判定规则）、message（中文说明）|

status 为 INSUFFICIENT（任一组不足，p_value 为 null）、WARN（触发）或 OK（其余）。
金额、计算所得比率、概率均为定点字符串，分别保留 2、8、12 位小数，ROUND_HALF_UP。用未舍入值判定，极小概率显示可能为零。thresholds 保留输入小数位数，零统一输出为 `0`。

Markdown 按预算、员工薪带、公平性、风险提示的顺序展示。未分层维度显示“全体”，无检验概率显示“—”。员工、职级、部门和群组代码在表格和警报消息中转义下划线。例如 `A-__B__` 在 Markdown 源文中写作 `A-\_\_B\_\_`，GFM 渲染后仍与 `A-B` 区分。JSON 保留原始代码。

## 大样本输出

每层有 g 个群组时产生 g × (g − 1) / 2 行，各层相加。所有员工同职级同部门且每人一组时，200 人产生 59,700 行，2,000 人产生 5,997,000 行，均为 INSUFFICIENT。提高 min_group 只影响检验资格，不减少输出行数。新人与资深员工逐对触发的倒挂警报也可能随人数呈平方增长。

CLI 的 JSON 和 Markdown 均逐行写入标准输出，保留员工数据、分组统计和触发公平性警报的行号，不缓存全部比较行或警报。运行时间和输出体积仍随组对数及警报数增长。大报告建议将标准输出重定向到容量充足的文件，避免在终端、渲染器或调用方一次性加载全文。Python 函数 `calculate(data)` 会在内存中构建完整列表，适用于小报告。

## 资源索引

- engine.py 提供离线命令行、脱敏演示和中英文代码字段。
- test_engine.py 提供进程内 unittest 边界、输入校验、示例、命令行入口与流式输出测试。
