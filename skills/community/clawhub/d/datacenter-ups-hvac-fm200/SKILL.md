---
name: datacenter-ups-hvac-fm200
display_name: "机房 UPS 后备蓄电池容量、精密空调制冷热负荷与七氟丙烷气体灭火药剂量/泄压口核算器"
version: "1.0.0"
description: "Offline Decimal checks for redundant UPS, batteries, sensible cooling, agent mass and pressure relief."
description_zh: "复核单机房供电与制冷冗余、电池续航、七氟丙烷药量、逐瓶密度及泄压面积。"
---
# 使用示例

在本目录使用 Python 3.10+。将下方 JSON 保存为 input.json，可得到无告警的边界案例。

```shell
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

--demo 和 --input 路径必选其一。--format 支持 json（默认）或 md。
成功返回 0，加 --strict-exit 且有 CRITICAL 时返回 2（演示即如此）。参数或输入错误返回 1，错误写 stderr。
-h 或 --help 显示帮助。

```json
{
  "it_kw": 9,
  "ups": {"mode":"N+1","units":2,"unit_kva":10,"unit_kw":9,"pf":0.9},
  "battery": {"minutes":48,"dc_v":100,"efficiency":0.9,"dod":0.8,"temp_factor":1,"string_ah":100,"strings":1},
  "hvac": {"ups_kw":0.4,"lighting_kw":0.2,"envelope_kw":0.3,"occupants_kw":0.1,"margin_pct":8,"units":2,"unit_kw":12,"shr":0.9},
  "fire": {
    "volume_m3":161,"concentration_pct":8,"altitude_k":1,"vapor_m3_kg":0.14,
    "discharge_s":10,"pressure_pa":900,"vent_m2":0.05,
    "cylinders":[{"id":"C1","liters":110,"fill_kg":101,"residual_kg":1}]
  }
}
```

## 输入契约

UTF-8 JSON（允许 BOM），层级与字段严格同上，全部必填，禁止重键或额外字段。
数值接受 JSON 数字或普通十进制字符串（整数部分 1 至 9 位，可带负号），
默认正数且小于十亿，最多六位小数，负零归零。比例为 (0,1]。台数、串数为非负整数。
所有设计参数、系数和判定阈值均为**拟议 / PENDING_POLICY_PARAM**，须由项目专业人员确认。

- it_kw 是 IT 有功负载。ups.mode 为 N+1 或 2N，units 为总台数，2N 须为偶数。
  unit_kva、unit_kw 为单机视在、有功额定值，后者数值不能更大。pf 为负载功率因数比例。
- battery.minutes 为目标分钟，dc_v 为直流母线电压 V。efficiency、dod、temp_factor
  分别为逆变效率、放电深度、温度可用容量比例。string_ah 为单串 Ah，strings 为每组并联串数。
  N+1 假设共用可用电池组，2N 假设两路各配相同独立电池组。
- hvac 的 ups_kw、lighting_kw、envelope_kw、occupants_kw 为附加显热 kW（可零），
  margin_pct 为非负余量百分数，units 为总台数，unit_kw 为单机总冷量，shr 为显热比比例。
- fire 的 volume_m3 为净容积 V，concentration_pct 为浓度 C（百分数，小于 100），
  altitude_k 为海拔系数 K，vapor_m3_kg 为比容 S，discharge_s 为喷放秒数，
  pressure_pa 为允许内压 Pa，vent_m2 为有效泄压面积（可零）。
  cylinders 为 0 至 1000 只同时喷放的瓶，id 匹配 [A-Za-z][A-Za-z0-9_-]{0,31}，忽略大小写唯一。
  liters 为瓶容积 L，fill_kg 为充装质量，residual_kg 为不可喷放质量，两者非负且后者不超过前者。

## 边界和规则

下表触发条件均为 CRITICAL，恰好相等通过。无单独警告级别。N+1 可用台数为总数减一（最低零），2N 为一半。

|代码|触发条件|
|---|---|
|UPS_KVA|可用台数 × unit_kva × pf < it_kw|
|UPS_KW|可用台数 × unit_kw < it_kw|
|BATTERY|每组实装 Ah < it_kw × 1000 × minutes / (60 × dc_v × efficiency × dod × temp_factor)，所需串数为需求 Ah 除以单串 Ah 向上取整|
|HVAC|停一台后的总冷量 × shr < (IT + 四项附加显热) × (1 + margin_pct / 100)|
|AGENT|可喷放总量 U（各瓶充装减剩余之和）< W = K × V × C / [S × (100 − C)]|
|DENSITY|单瓶 fill_kg × 1000 / liters > 950 kg/m³|
|VENT|有效面积 < 0.15 × Q / √pressure_pa，Q = max(W,U) / discharge_s，单位 kg/s|

## 输出契约

JSON 根字段 title、policy、disclaimer、it_kw 及下列对象或数组。
所有数值输出为定点字符串，按 12 位小数舍入，极小值扩展至 12 位有效数字，
ROUND_HALF_UP，去掉小数末尾零，判定不使用展示舍入值。
Markdown 按风险、电源与电池、空调、七氟丙烷分节。

- power 含 mode、active_units、required_kva、available_kva、available_kw、
  required_ah、installed_ah、required_strings、installed_strings、autonomy_min（实装折算续航）。
- cooling 含 sensible_kw、target_kw（含余量）、required_total_kw（目标除以 shr）、
  available_total_kw、available_sensible_kw。
- fire 含 required_kg、usable_kg、density_limit_kg_m3、flow_kg_s、vent_factor、
  required_vent_m2、installed_vent_m2、cylinders（逐项 id、density_kg_m3）。
- alerts 为数组，每项含 level、code、message，正常为空。

仅供机电清单辅助预核算，不替代注册专业人员设计签章、消防审查或最终审计。
仅按稳态能量和均匀负荷估算，未模拟电池放电曲线、老化、潜热、管网瞬态、人员安全浓度或围护结构强度。
须另核设备适用充装限制、实际喷放特性及项目规范。

## 资源索引

- engine.py 提供离线 CLI 与演示。
- test_engine.py 提供标准库 unittest 回归测试。
