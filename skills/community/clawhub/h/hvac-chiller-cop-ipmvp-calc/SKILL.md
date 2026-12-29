---
name: hvac-chiller-cop-ipmvp-calc
display_name: "智慧建筑暖通冷机 COP/EER、冷却塔逼近度与 IPMVP 节能基线核验器"
version: "1.0.0"
description: "Check synchronized chiller telemetry, tower approach and adjusted Option B/C electricity savings."
description_zh: "辅助复核水冷冷站同步采样、能效红线及合同能源管理节电量。"
---
# 智慧建筑暖通冷机 COP/EER、冷却塔逼近度与 IPMVP 节能基线核验器

适用场景包括冷站运行巡检、换热异常筛查、EPC 节能量复核。仅作辅助核验，不构成最终审计、IPMVP 认证或结算依据。

## 使用示例

在本目录运行 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 和 --input 路径必选其一。--format 可选 json 或 md（默认）。--strict-exit 遇 CRITICAL 返回 2，否则成功返回 0。输入或参数错误返回 1。演示含模拟异常，严格模式返回 2。

```json
{
  "thresholds": {"chiller_cop_min": 4, "plant_cop_min": 3},
  "rows": [
    {"id":"A","timestamp":"2025-07-01T08:00:00Z","flow_m3_h":180,
     "supply_c":7,"return_c":12,"chiller_kw":200,"pump_kw":30,"tower_kw":10,
     "tower_out_c":29,"wet_bulb_c":25,"condenser_out_c":34}
  ],
  "mv": {
    "option":"B","start":"2025-07-01T00:00:00Z","end":"2025-08-01T00:00:00Z",
    "baseline_kwh":90000,"report_kwh":81000,"base_cdd":240,"report_cdd":260,
    "kwh_per_cdd":100,"base_load":500,"report_load":490,"kwh_per_load":50,
    "yuan_per_kwh":0.85,"kg_co2_per_kwh":0.52
  }
}
```

示例冷量 1046.5 kW，调整基线 91500 kWh，节电 10500 kWh，节费 8925 元，减排 5460 kg CO₂，无预警。

## 输入约定

UTF-8 JSON 对象，拒绝重复键、未知键。数值为定点数或对应字符串，整数部分 1 至 12 位，小数最多 6 位，禁止布尔、指数、非有限值及空白。除湿球温度外均非负，负零归零。请仅传脱敏数据。

- rows 必填，1 至 10000 行。每行必填唯一 id（ASCII 字母开头，后续仅 ASCII 字母、数字、下划线或短横线，总长至多 32）和 timestamp。时间统一为 YYYY-MM-DDTHH:MM:SSZ，严格递增，在报告期 [start, end) 内。
- 每行代表同一冷站同一时刻，传感器须在上游对时，缺测可省略或填 null。flow_m3_h 为冷冻水流量 m³/h，supply_c、return_c 为冷冻供回水温度。chiller_kw、pump_kw、tower_kw 为冷机、水泵合计和塔风机电功率 kW。
- tower_out_c 为塔出水（视同冷凝器进水），wet_bulb_c 为室外湿球，condenser_out_c 为冷凝器出水。水温 0 至 100 °C，湿球 −80 至 100 °C。要求回水 ≥ 供水，冷凝器出水 ≥ 塔出水 ≥ 湿球，已知相邻值逆序报错。
- mv 必填，内部字段全部必填。option 为 B（改造设备隔离计量）或 C（整体设施计量），start < end。baseline_kwh 为正基期电量，report_kwh 为报告期计量电量。两期需等时长、同边界。base_cdd、report_cdd 为同基准制冷度日，base_load、report_load 为同单位业务负荷。kwh_per_cdd、kwh_per_load 为各自每单位增量电量。yuan_per_kwh 为元/kWh，kg_co2_per_kwh 为 kg CO₂/kWh。
- thresholds 可省略或仅覆盖部分键，全部为正。以下默认及自定义阈值均为 **拟议 / PENDING_POLICY_PARAM**。

## 判定边界

|键|默认值|小于|等于|大于|
|---|---:|---|---|---|
|chiller_cop_min|4|CRITICAL LOW_CHILLER_COP|通过|通过|
|plant_cop_min|3|CRITICAL LOW_PLANT_COP|通过|通过|
|chilled_dt_min|3 °C|CRITICAL LOW_DELTA_T|通过|通过|
|approach_max|5 °C|通过|通过|WARNING HIGH_APPROACH|
|condenser_dt_max|6 °C|通过|通过|WARNING HIGH_CONDENSER_DT|

## JSON 输出与计算

根字段 title、policy、disclaimer、thresholds（生效全量）、rows、mv、alerts。数值输出为定点字符串，ROUND_HALF_UP 保留六位，元保留两位，零统一为 "0"。按未舍入值判定和计算，缺少依赖的指标为 null，Markdown 显示 —。

- rows 每行保留 id、timestamp。chilled_dt_c = 回水 − 供水。cooling_kw = 4.186 kJ/(kg·K) × 1000 kg/m³ × 流量 × 冷冻温差 / 3600。plant_kw 为三项功率之和。
- chiller_cop、plant_cop 为冷量分别除以冷机和全站功率。按 1 RT = 3.51685284 kW，plant_eer = 全站 COP × 12 / 3.51685284（Btu/Wh），plant_kw_per_rt = 3.51685284 / 全站 COP。
- approach_c = 塔出水 − 湿球，condenser_dt_c = 冷凝器出水 − 塔出水。两项独立判断，异常仅提示复核流量、散热和污垢，无法单独确诊结垢。
- 缺测 SENSOR_GAP、零流量 ZERO_FLOW、零冷机功率 ZERO_CHILLER_POWER、零总功率 ZERO_PLANT_POWER 均为 WARNING。仅流量与冷机功率均正且温差已知时计算能效及判断三条红线。全站指标还需功率齐全。运行中零温差时 COP 和 EER 为零，kW/RT 为空。
- mv 返回 option、start、end、baseline_kwh、report_kwh。weather_adjustment_kwh = (report_cdd − base_cdd) × kwh_per_cdd，load_adjustment_kwh = (report_load − base_load) × kwh_per_load。adjusted_kwh 为基期电量加两项调整，负值报错。savings_kwh = adjusted_kwh − report_kwh，负值保留并报 WARNING NEGATIVE_SAVINGS。savings_yuan 和 reduction_kg_co2 分别为节电量乘电价和排放因子。
- alerts 为对象数组，含 level、code、id（报告期预警为 null）、message，无预警为空数组。

B/C 使用相同的外部给定线性模型，按所选边界提供独立计量电量，无需从瞬时采样积分。使用前需核实边界、仪表、基期可比性、系数与因子，避免重复计入天气影响。工具不拟合模型、不验证校准或不确定度，不处理非例行调整。

## 资源索引

- engine.py 提供离线 CLI 与脱敏演示。
- test_engine.py 提供边界、输入校验与命令行回归测试。
