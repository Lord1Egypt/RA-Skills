---
name: ev-fleet-charge-tco-calc
display_name: "新能源车队/园区充电桩错峰调度负荷核算与电车/油车全生命周期 TCO 对比器"
version: "1.0.0"
description: "Schedule depot charging by tariff and deadline, check transformer load and compare fleet ownership costs."
description_zh: "按分时电价及离站期限排充，检查负荷、桩车比、成本、回本里程和年减排。"
---
# 新能源车队/园区充电桩错峰调度负荷核算与电车/油车全生命周期 TCO 对比器

适用于车队夜充、短停补电、配桩及车辆采购方案比选。所有阈值、电价、补贴与排放因子均为**拟议 / PENDING_POLICY_PARAM**。
仅为辅助测算工具，不构成最终审计、供电安全或投资结论。

## 使用示例

在技能目录内使用 Python 3.10+。必选 `--demo` 或 `--input <path.json>` 之一，路径 `-` 读取标准输入。
`--format json|md` 默认 md，`--strict-exit` 使存在 CRITICAL 时返回 2。其余有效运行返回 0，输入或参数错误返回 1 并写 stderr。
`-h` 或 `--help` 查看帮助。演示包含超载和缺桩。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input scenario.json --format json --strict-exit
```

scenario.json 示例（UTF-8，允许 BOM）

```json
{
  "step": 15, "chargers": 1, "charger_kw": 20, "transformer_kw": 30,
  "efficiency": 0.8, "target_ratio": 1,
  "windows": [
    {"start": 0, "end": 15, "band": "flat", "price": 0.8, "base_kw": 5},
    {"start": 15, "end": 30, "band": "valley", "price": 0.4, "base_kw": 10}
  ],
  "vehicles": [
    {"id": "V1", "arrival": 0, "departure": 30, "battery_kwh": 40, "soc": 0.5, "target_soc": 0.6}
  ],
  "years": 5, "charger_life": 10, "annual_km": 10000,
  "ev_kwh_100km": 20, "winter_loss": 0, "ice_l_100km": 8, "fuel_price": 8,
  "grid_factor": 0.5, "fuel_factor": 2.3, "battery_reserve": 400, "charger_capex": 10000,
  "ev": {"purchase": 120000, "subsidy": 5000, "residual": 25000, "maintenance": 1000, "insurance": 3000},
  "ice": {"purchase": 100000, "subsidy": 0, "residual": 20000, "maintenance": 2000, "insurance": 3000}
}
```

示例返回 0，谷段购电 5 kWh，峰值 30 kW。电车与油车 TCO 分别为 122000.00、137000.00 元，静态回收期 4.166667 年。

## 输入字段

仅接受示例结构，所有字段必填，不接受额外或重复键。整数项须为 JSON 整数。
其他数值用普通十进制数或数字字符串（整数部分至多 10 位），范围 0 至 1000000000，最多六位小数，禁用指数、布尔和非有限数。金额单位为元。

|字段|含义与约束|
|---|---|
|step, chargers|分钟步长整数 15 或 60，单枪桩数整数 1–1000|
|charger_kw, transformer_kw|单桩电网侧功率及场站有功容量上限，均为正 kW|
|efficiency, target_ratio|充电效率 (0,1]，目标桩数/车数大于 0|
|windows[]|1–96 个连续升序时窗，总跨度至多 1440 分钟|
|start, end, arrival, departure|从首日零点起算的整数分钟 0–2880，步长对齐，左闭右开，起点严格小于终点。跨日加 1440，车辆区间须在时窗内|
|band, price, base_kw|valley/flat/peak 即谷/平/峰，实际元/kWh，非充电基础负荷 kW|
|vehicles[]|1–64 辆，每车一个停车区间|
|id, battery_kwh, soc, target_soc|唯一脱敏编号，英文字母开头，后接至多 31 个英文字母、数字、下划线或短横线。容量正 kWh，0 ≤ 初始 SoC ≤ 目标 SoC ≤ 1|
|years, charger_life|比较年数、桩摊销寿命，均为整数 1–100|
|annual_km, ev_kwh_100km, ice_l_100km|每车年公里、每百公里电池耗电 kWh、油耗 L，均为正|
|winter_loss, fuel_price|全年等效续航折损 [0,1)，元/L|
|grid_factor, fuel_factor|拟议 kg CO₂/kWh、kg CO₂/L|
|battery_reserve, charger_capex|每辆电车年换电池储备、每桩初始投资|
|ev, ice|电车、油车两种方案的单车参数对象|
|purchase, subsidy, residual, maintenance, insurance|正购置价、一次性补贴、期末残值、年保养费、年保费。补贴加残值不得超过购置价|

## 确定性规则与边界

每车需求为容量乘 SoC 差。每步单车入电上限为桩功率 × 步长小时 × 效率，总上限再乘桩数。
按离站分钟、编号排序，以可增广路径转移已排电量，保留在先车辆已满足的总量，优先填入可达的最低实际电价，等价取较早时段。
允许步内分时换枪，忽略切换损失。负荷为步平均购电功率加基础负荷，容量仅作告警，调度不自动削峰。

|检查|小于|等于|大于|
|---|---|---|---|
|负荷对容量|正常|正常|CRITICAL OVERLOAD|
|入电对需求|CRITICAL SHORTFALL|正常|调度禁止|
|实际对目标桩车比|WARNING RATIO_GAP|正常|正常|
|购电对零|禁止|WARNING NO_SAMPLE，tco 为 null|按实排均价外推|

年车队公里为车数乘每车年里程。年购电为年公里 × 电耗 ÷ 100 ÷ (1−折损) ÷ 效率，年燃油为年公里 × 油耗 ÷ 100。
年减排为燃油排放减购电排放。调度欠充或超限时仍按实排购电加权均价估算完整年里程，需复核方案可行性。
TCO 为购置减补贴及残值，加年能源、保养、保险、储备之和乘年数，再加桩总投资按寿命直线摊销（封顶原值）。
静态回收期为含全部桩款的净初始价差除以年运营节省，不含残值及摊销。价差非正则为 0，否则年节省非正返回 null。
回收公里为回收年数乘车队年公里，可外推超过比较期。无折现、涨价、需量费计价、桩重置或瞬时电气保护模拟。

## JSON 输出

十进制结果为定点字符串，金额两位，其他六位，零统一为 `"0"`。Decimal 精度 120，ROUND_HALF_UP，仅展示舍入，极小非零值可能显示零。阈值判断用未舍入值。

- title, policy, disclaimer 为标题、拟议标记及免责声明。alerts[] 含 level, code, message。
- grid_factor, fuel_factor, transformer_kw, target_ratio 回显参数。peak_kw 为最大总负荷，ratio 为实际桩车比，charger_gap 为目标桩数向上取整后所缺桩数（非负整数）。
- grid_kwh, cost 为调度总购电及费用。schedule[] 含 start, end（整数分钟）, band, price, base_kw, grid_kwh, load_kw（含基础负荷）, battery_kwh（编号到本步正入电量的映射）。
- vehicles[] 含 id, departure（整数分钟）, need_kwh, delivered_kwh, missing_kwh, final_soc，依次为编号、离站时间、需求、入电、缺口和离站电量比例。
- tco 含 avg_price, annual_grid_kwh, annual_fuel_l, annual_co2_saved_kg（均价、年购电、年用油、年减排），ev, ice 两个方案对象，以及 tco_saved, upfront_gap, annual_saved, payback_years, payback_km（油减电总节省、电减油初始差、油减电年运营节省及可空回收年数与公里）。
- tco.ev 与 tco.ice 均含全队全期 purchase, subsidy, residual, energy, maintenance, insurance, reserve, charger, total, per_km（购置、补贴、残值、能源、保养、保险、储备、桩摊销、合计及元/公里）。油车储备及桩摊销为零。

## 资源索引

- `engine.py` 提供离线 CLI、脱敏演示及计算函数。
- `test_engine.py` 提供标准库单元测试及 CLI 回归验证。
