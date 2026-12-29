---
name: fiber-5g-link-poe-budget
display_name: "光纤/无线链路光功率衰减预算（Link Budget）与 PoE 交换机供电功率预算核算器"
version: "1.0.0"
description: "Offline Decimal pre-check for optical receive windows, free-space RSSI and constant-power PoE loads."
description_zh: "用于园区网络方案比选、光模块收光窗口核对、5G 自由空间估算与接入交换机供电复核。"
---
# 链路与供电预算

仅供工程辅助预检，不代替认证设计、现场实测或最终审计。
所有默认值、阈值及可配置参数均为**拟议 / PENDING_POLICY_PARAM**，须按设备资料与项目条件复核。

## 使用示例

在技能目录使用 Python 3.10+。将下列 JSON 保存为 UTF-8 文件 input.json。

```json
{
  "fiber": [
    {"id":"F1","wavelength_nm":1310,"fiber_km":10,"connectors":2,"splices":5,
     "tx_dbm":-3,"sensitivity_dbm":-20,"overload_dbm":-2,"min_loss_db":2}
  ],
  "wireless": [
    {"id":"W1","distance_km":1,"frequency_mhz":1000,"tx_dbm":20,"target_dbm":-72.44}
  ],
  "switches": [
    {"id":"S1","budget_w":30,"voltage_v":50,"ports":[
      {"id":"P1","standard":"802.3af","cable":"Cat6","length_m":100,"pd_w":9.7}
    ]}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例文件总光损耗 8 dB，无线余量 0 dB，端口送出 10 W，预算剩余 20 W，退出 0。
内置演示有严重告警。--demo 与 --input 路径必选其一。--format 可选 json 或 md（默认 md）。
--strict-exit 使 CRITICAL 返回 2，否则有效输入返回 0。输入及参数错误返回 1，错误写至标准错误流。-h 或 --help 查看帮助。

## JSON 输入

根对象至少含 fiber、wireless、switches 中一项。各组及 ports 都是 1 至 1000 条对象的数组。
每条均必填全局唯一 id，区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，仅用脱敏代号。
拒绝重复键、多余字段、null 和布尔值。键名和字符串值不得含 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后也不接受。
数值可用 JSON 数或十进制字符串，两者均须匹配 `-?[0-9]{1,8}(?:\.[0-9]{1,12})?`，不接受科学计数法、NaN 或无穷大。未加引号的数字还须符合 JSON 语法，整数部分不可有多余前导零。
下列范围含端点，另标严格正值。损耗与预留默认允许 0 至 1000 dB。

|组|除 id 外必填|可选字段与默认值|
|---|---|---|
|fiber|wavelength_nm 取 850、1310、1550，fiber_km 正且 ≤1000，tx_dbm、sensitivity_dbm、overload_dbm 均为 -200 至 100，min_loss_db 为 0 至未加预留的物理损耗|db_per_km 按上述波长依次为 3、0.35、0.22（正且 ≤1000），connectors、splices 默认 0（整数 ≤10000 且非负），connector_db 0.5，splice_db 0.1，passive_db 0，margin_db 3.0|
|wireless|distance_km 正且 ≤100000，frequency_mhz 正且 ≤1000000，tx_dbm、target_dbm 为 -300 至 100|tx_gain_dbi、rx_gain_dbi 为 -100 至 100，cable_db、fade_db 为损耗，四项默认 0|
|switches|budget_w 正且 ≤1000000，ports|voltage_v 默认 54，范围 50 至 57|
|ports|standard 取 802.3af、802.3at、802.3bt 字符串，cable 取 Cat5e 或 Cat6，length_m 为 0 至 10000，pd_w 正且 ≤1000|ohm_per_m 为单导体电阻，正且 ≤1，按线型依次默认 0.0938、0.075 Ω/m|

## 计算与边界

光纤物理损耗为距离乘衰减率、两类接点数量乘各自单损及分光器/WDM 合计 passive_db 之和。
总损耗另加预留。最弱、最强功率分别为发射功率减总损耗、减用户提供的最小损耗。灵敏度必须严格低于过载点。
无线 FSPL = 20 × ln(km × MHz) / ln(10) + 32.44。RSSI 为发射功率加两端增益，减 FSPL、馈线和衰落损耗。

af、at、bt 的拟议 PD/PSE 上限（W）分别为 12.95/15.4、25.5/30、71/90。
假设均流，回路电阻 R 为单导体电阻率参数乘长度再除以并联回路数（依次 1、1、2）。
令 P 为 PD 功率，V 为供电电压，Δ = V² − 4RP。取 I = 2P/(V + √Δ)，压降 IR。
送出功率 Q = VI = 2PV/(V + √Δ)，线损 Q − P = I²R。端口上限按 2PV > PSE 上限 × (V + √Δ) 判定，避免循环小数电流的舍入影响等号。
交换机对所有端口的送出功率求和。√Δ 可精确表示时保留 Q 的精确分数，否则采用 80 位有效数字的 Decimal 计算结果。各项以分数累加后比较预算，剩余功率为预算减合计。

|CRITICAL 代码|触发条件|相等时|
|---|---|---|
|FIBER_WEAK / FIBER_OVERLOAD|最弱低于灵敏度 / 最强高于过载点|通过|
|RSSI_LOW|RSSI 低于目标|通过|
|RUN_LONG|长度超过 100 m|通过|
|PD_LIMIT / PSE_LIMIT|负载 / 送出功率超过对应上限|通过|
|NO_POWER_SOLUTION|Δ 小于 0|可计算|
|BUDGET_EXHAUSTED|送出合计 ≥ 预算|告警|

无解端口以 PD 功率作为下界参与预算告警，实际合计和余量未知。超长仍计算。
仅模拟固定发射功率、自由空间和稳态恒功率负载，未覆盖遮挡干扰、协商细分等级、启动浪涌、温升或设备最低工作电压。

## JSON 输出

数值均为十进制字符串。Decimal 工作精度为 80 位有效数字，先按上述规则比较，再按 ROUND_HALF_UP 显示至多 12 位小数，负零归零。极小的非零余量也可能显示为 0。
根字段为 policy、disclaimer、fspl_constant_db、max_length_m 及以下数组，未输入的组返回空数组。

- alerts 每条含 level（CRITICAL）、id、code、message。
- fiber 每条含 id、wavelength_nm、db_per_km、fiber_db、connectors_db、splices_db、passive_db、margin_db、total_loss_db、min_loss_db、weak_dbm、strong_dbm、sensitivity_margin_db、overload_margin_db。后两项分别为最弱减灵敏度、过载点减最强。
- wireless 每条含 id、fspl_db、rssi_dbm、target_dbm、margin_db（RSSI 减目标）。
- switches 每条含 id、budget_w、voltage_v、pd_total_w、pse_total_w、remaining_w、ports。存在无解时 pse_total_w、remaining_w 为 null。
- ports 每条含 id、standard、cable、length_m、pd_w、loop_ohm、current_a、drop_v、loss_w、pse_w。无解时末四项为 null。

## 资源索引

- engine.py 离线计算与报告入口
- test_engine.py 单元和命令行测试
- SKILL.md 输入契约与判定说明
