---
name: smart-pole-lighting-emc-calc
display_name: "市政路灯/智慧灯杆配电负载、多时段调光节能率与合同能源管理（EMC）效益分成核算器"
version: "1.0.0"
description: "Audit copper feeder loads, seasonal LED dimming and annual shared savings with Decimal."
description_zh: "按杆及回路校核配电，核算照明节能、减排、分年分成、ESCO 内部收益率与回收期。"
---
# 市政路灯与智慧灯杆 EMC 核算

适用于高压钠灯或金卤灯改 LED 的方案比选和合同复核。仅作辅助测算，非最终审计、设计或结算依据。
全部项目参数及压降限值均为**拟议 / PENDING_POLICY_PARAM**。默认 5% 为待核项目口径，适用要求须另行确认。

## 使用示例

在技能目录运行，Python 3.10+，无需安装依赖。把下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 和 --input 路径必选其一。--format 可选 json 或 md（默认）。--strict-exit 使含 CRITICAL 的报告返回 2，
否则成功返回 0（含仅 WARNING）。输入或参数错误写入标准错误并返回 1。-h 或 --help 显示帮助。
演示含超限及未回收投资，首条命令返回 2。

```json
{
  "circuits": [
    {"id":"F1","voltage_v":200,"pf":1,"area_mm2":7,
     "poles":[{"id":"P1","phase":"A","distance_m":400,
               "baseline_w":2000,"led_w":500,"screen_w":500}]}
  ],
  "seasons": [
    {"days":365,"hours":10,"stages":[
      {"end_h":6,"power_pct":100},{"end_h":10,"power_pct":50}
    ]}
  ],
  "tariff":"0.5","co2_factor":"0.6","investment":1460,
  "sharing":[{"from_year":1,"to_year":1,"esco_pct":50,"municipal_pct":50}]
}
```

示例 A 相 5 A，压降 5% 放行。年节电 5840 kWh（80%），节费 2920 元，减排 3504 kg。
双方各分 1460 元，ESCO 年 IRR 为 0%，回收期 1 年，退出码 0。

## 输入契约

UTF-8 JSON 对象，可带 BOM。拒绝重复键、未知字段、空数组、布尔数值及科学计数法（含数字字符串）。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000–001F、U+007F–009F），转义后也不接受。
除注明可选外均必填。数值用普通非负十进制数或数字字符串，整数部分最多 9 位，小数最多 6 位，
最大 999999999。允许零的字段将负零按零处理。天数和年份仅用 JSON 整数。所有 id 全局唯一，区分大小写，ASCII 字母开头，
总长 1–32，只可含 ASCII 字母、数字、下划线及短横线。

|位置|字段与约束|
|---|---|
|根|circuits、seasons、sharing 为非空对象数组。可选 drop_limit_pct ∈ (0,100]，默认 5|
|根|tariff 元/kWh，co2_factor kg CO₂/kWh，investment 为 ESCO 期初投资元，正数且最多两位小数|
|circuits[]|id、正相电压 voltage_v（V）、统一功率因数 pf ∈ (0,1]、正铜线截面 area_mm2（mm²）、非空 poles 数组|
|poles[]|id、phase 为 A/B/C、距起点正单程距离 distance_m（m）、正基准功率 baseline_w 和正 LED 功率 led_w（每杆照明总 W）|
|poles[] 可选|cell_5g_w、camera_w、sensor_w、screen_w、charger_w 分别为微站、摄像、传感、信息屏、充电总 W，各默认 0|
|seasons[]|days 为 1–366，合计 365 或 366。hours 为每日燃灯小时 (0,24]，stages 为非空数组|
|stages[]|end_h 为开灯起累计小时，从 0 起严格递增，末值等于 hours。power_pct 为实际输入功率百分数 [0,100]|
|sharing[]|from_year、to_year 为含端点年份 1–100，从 1 连续升序无重叠。esco_pct、municipal_pct 各为 [0,100]|

## 核算规则与边界

- 同一径向回路按单相挂载同时满载。杆功率为 LED 加挂载功率，相电流为相功率除以 U×pf。
  三相不平衡率为最大相电流绝对偏差除以三相平均值，含空相，仅展示。
- 各相按独立等截面相零往返电阻估算末端压降百分数 100×2×0.0175×Σ(W×m)/(截面×pf×U²)，
  铜电阻率单位 Ω·mm²/m。未模拟共用零线矢量、电抗、温升、保护或载流量。
- 基准 kWh 为总基准 W×全年燃灯小时/1000。LED 用等效小时 Σ(天数×段时长×功率百分数/100) 替换燃灯小时。
  挂载不参与节能。差额除以基准得节能率，分别乘单价和排放因子得节费与减排。需现场计量复核。
- 每年重复相同节费。节费先取分，分成基数为节费与零的较大值。ESCO 按比例取分，市政取余。
  期初负投资，年末回款，静态回收按跨零年内均匀线性插值。未计融资、税费、运维、残值与衰减。
- Decimal 基础精度 96 位，按 ROUND_HALF_UP 舍入，压降用未舍入乘积比较。
  ESCO 年 IRR 以净现值为零的年利率为准，按 0.000001 个百分点的显示精度二分。
  在相邻显示值的中点，以期初负投资为初值，逐年乘以（1 + 年利率）再加当年回款。
  按合同年数和因子位数扩充精度，精确判断期末余额的符号。余额为零时取远离零的一侧。
  例如单年投资 2000000 元、回款 2000000.01 元时，0.0000005% 显示为 0.000001%。

|条件|处理|
|---|---|
|压降低于或等于限值 / 高于限值|放行 / CRITICAL VOLTAGE_DROP，仍展示财务测算|
|分成合计低于或高于 100% / 等于 100%|CRITICAL SHARE_CONFLICT，暂停全部结算 / 正常分成|
|节电量 ≤ 0|WARNING NO_SAVINGS，保留带符号节费，分成为零|
|正常分成且合同末 ESCO 累计净额 < 0|WARNING NO_PAYBACK，等于零视为已回收|

## JSON 输出

金额字符串保留两位，其他计算值字符串保留六位。天数、年份为整数，over_limit 为布尔值。

|位置|字段|
|---|---|
|根|policy、disclaimer、drop_limit_pct、circuits、annual、emc、alerts|
|circuits[]|id、total_w、max_current_a、imbalance_pct、poles、phases|
|poles[]|id、phase、total_w、current_a|
|phases 下 A/B/C 各对象|total_w、current_a、drop_pct、over_limit|
|annual|seasons、baseline_kwh、led_kwh、saved_kwh、savings_pct、savings_yuan、co2_kg|
|annual.seasons[]|days、burn_h、equivalent_h（该季合计）|
|emc|investment_yuan、years、irr_pct、payback_years。无正回款时 IRR 为 null，未回收时回收期为 null。分成冲突时两者均为 null 且 years 为空|
|emc.years[]|year、esco_pct、municipal_pct、esco_yuan、municipal_yuan、esco_balance_yuan（含期初投资）|
|alerts[]|level、code、message，无风险时为空数组|

## 资源索引

- engine.py 提供离线 CLI 和内置演示。
- test_engine.py 提供边界、示例与 CLI 回归测试。
