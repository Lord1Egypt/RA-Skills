---
name: compressor-unload-vfd
display_name: "压缩空气泄漏与变频节电测算"
version: "1.0.0"
description: "Estimate idle air losses, repair savings, incremental VFD savings and annual net benefit from offline power curves."
description_zh: "用离线流量和功率曲线拆分修漏与变频节电，测算年净收益。"
---
# 压缩空气泄漏与变频节电测算

适用于厂务空压系统无生产用气时段的改造初筛。仅作辅助测算，须由专业人员复核，不构成最终审计结论。
以下规则、阈值及未确认参数均为拟议 / PENDING_POLICY_PARAM。示例为虚构数据。

## 使用示例

在技能目录用 Python 3.10+ 运行。--demo 与 --input 二选一，--format 默认 md。

~~~sh
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
~~~

将以下示例保存为 UTF-8 input.json（可带 BOM）。

~~~json
{
  "fixed_curve": [{"flow_m3h":0,"power_kw":6},{"flow_m3h":120,"power_kw":18}],
  "vfd_curve": [{"flow_m3h":0,"power_kw":3},{"flow_m3h":120,"power_kw":21}],
  "periods": [{"id":"夜间","unloaded_hours":1200,"measured_m3h":80,"residual_m3h":20}],
  "tariff_yuan_kwh":"0.8",
  "annual_cost_yuan":5000
}
~~~

示例泄漏量由 96000 降至 24000 m³，修复节电 7200 kWh，变频增量 2400 kWh，年净收益 2680 元，退出 0。
内置演示另含变频增耗时段且年净收益为负，严格模式退出 2。

## 输入约束

各层仅接受列明的必填字段，拒绝重复键。数值用 JSON 数字或十进制字符串，整数部分 1 至 16 位 ASCII 数字，
可带小数点和 1 至 6 位小数，范围 0 至 10^15，负零归零。拒绝布尔值、科学计数、非有限值、空白及控制字符。

|顶层字段|内容|
|---|---|
|fixed_curve、vfd_curve|原机、变频机各 2 至 1000 个点的数组。每点含严格递增的 flow_m3h（m³/h）和不下降的 power_kw（kW），正流量对应正功率|
|periods|同一系统年度互不重叠时段数组，1 至 1000 条|
|tariff_yuan_kwh|统一电价（元/kWh）|
|annual_cost_yuan|修漏和变频合计年增量成本（元），含自行折算的年化投资和运维，勿重复计入电费|

每时段含 id（区分大小写且唯一的字符串，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字）、
unloaded_hours（年卸载小时数，正数，合计 ≤ 8784）、measured_m3h（修复前实测泄漏流量）、
residual_m3h（修复后实测或拟议剩余流量，不超过修复前）。两流量单位均为 m³/h。

## 计算与边界

以无有效用气、相同压力及流量基准、修复前后时数相同为前提。曲线应表示对应需求下系统平均输入功率。
调用方核实年度天数、时段无重叠、测量口径及曲线适用性。未计生产时段、压力变化或分时电价影响。

- 各时段修复前后泄漏体积分别为对应流量乘小时数 h。
- 在原机曲线上分别查修复前后功率 A、B，在变频曲线上按修复后流量查 C。相邻点线性插值，含端点，禁止外推。
- 修复节电为 (A−B)×h，变频增量为 (B−C)×h。全年分别求和后相加，再乘电价得到节省电费，减年增量成本得到年净收益。
- Decimal 精度 80，ROUND_HALF_UP。插值功率先舍入至 12 位小数，节省电费及净收益各自显示至分，以金额舍入前净收益判级。

|条件|处理|
|---|---|
|所需流量低于曲线下限或高于上限|CRITICAL CURVE_CONFLICT，该时段 estimate 和全年 totals 为 null，保留其余明细|
|变频增量 < 0 / = 0 / > 0|负值保留并报 WARNING VFD_PENALTY，零或正值无此提示|
|全年净收益 < 0 / = 0 / > 0|依次为 CRITICAL NET_LOSS、WARNING BREAK_EVEN、无收益提示|

输入或参数无效退出 1。有效输入默认退出 0，加 --strict-exit 且存在 CRITICAL 时退出 2，仅 WARNING 仍退出 0。

## JSON 输出

对象字段如下，所有数值均为去掉小数末尾零的定点字符串。Markdown 提供中文摘要、时段明细与风险提示。

- title、policy、disclaimer 为标题、拟议标记、辅助工具声明。tariff_yuan_kwh、annual_cost_yuan 回显输入。
- periods 数组各项含原时段四字段、leakage_m3、residual_m3（修复前后体积）及 estimate。
  estimate 有效时含 before_kw、repaired_kw、vfd_kw（A、B、C）及 repair_kwh、vfd_increment_kwh。
- totals 有效时含 unloaded_hours、leakage_m3、residual_m3、repair_kwh、vfd_increment_kwh、
  saved_kwh（合计节电）、gross_yuan（节省电费）、net_yuan（年净收益）。
- alerts 为提示数组，每项含字符串 level、code、message，无提示时为空数组。

## 资源索引

- engine.py 提供离线 CLI、脱敏演示和报告。
- test_engine.py 提供标准库 unittest 回归测试。
