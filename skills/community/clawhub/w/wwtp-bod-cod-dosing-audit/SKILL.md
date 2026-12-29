---
name: wwtp-bod-cod-dosing-audit
display_name: "市政/工业污水处理厂 BOD/COD/总氮总磷去除率、出水达标与药剂投加吨水成本审计器"
version: "1.0.0"
description: "Audit daily wastewater removal, effluent, chemical costs, aeration and dry sludge using decimal arithmetic."
description_zh: "按单厂逐日台账复核六项污染物、碳源指标、药耗、曝气和污泥产量。"
---
# 污水处理厂逐日工艺复核

适用市政或工业污水厂运行交接、药费核对和出水异常排查。仅作环境工程辅助复核，非最终审计或法定达标结论。
全部默认及自定义阈值均为**拟议 / PENDING_POLICY_PARAM**，须自行对照项目许可、温度条件、监测口径与合同。
1A、1B 为模拟档位，未自动适配行业、季节或地方要求。

## 使用示例

在本目录使用 Python 3.10+，仅依赖标准库。下列 JSON 可保存为 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input - --format md < input.json
```

`--demo` 与 `--input 路径` 二选一，路径 - 表示标准输入，UTF-8 可带 BOM。
`--format` 选 md（默认）或 json。Markdown 的风险提示和逐日标题用行内代码显示记录 ID，JSON 保留原始 ID。
输入有效时默认返回 0。启用 `--strict-exit` 后，出现 CRITICAL、BLOCK 或进出水数值冲突（WARNING NEGATIVE_REMOVAL）时，输出完整报告并返回 2。无告警或仅有其他 WARNING 时返回 0。
参数或输入无效返回 1，错误写入标准错误。演示严格模式返回 2，以下样例返回 0。

```json
{
  "grade": "1A",
  "moisture_limit_pct": 80,
  "overrides": {"effluent_mg_l": {"TN": 14}, "dose_mg_l": {"PAC": 70}},
  "days": [{
    "id": "D1", "date": "2025-01-01", "flow_m3": 10000,
    "influent": {"COD":300,"BOD5":120,"SS":200,"NH3-N":30,"TN":40,"TP":4},
    "effluent": {"COD":40,"BOD5":8,"SS":7,"NH3-N":3,"TN":12,"TP":"0.4"},
    "chemicals": [{"kind":"PAC","kg":500,"yuan_kg":2}],
    "aeration_kwh": 3000, "wet_sludge_kg": 5000, "moisture_pct": 78
  }]
}
```

样例去除 COD 2600 kg，PAC 投加 50 mg/L，药费 0.1 元/m³，干泥 1100 kg/万 m³。

## JSON 输入

除 overrides 外，示例所列字段均必填。拒绝重复键、未知字段、布尔数值、非有限数及科学计数法（含数值字符串）。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义后解码出的字符。
数值用非负十进制 JSON 数或字符串，整数部分 1–18 位，小数部分可省略或为 1–12 位，负零归零。

- grade 取字符串 1A 或 1B，moisture_limit_pct 取 60 或 80。
- days 为非空数组，单厂每天一条。id 为唯一的 1–64 位 ASCII 字母、数字、下划线或短横线组合。
  date 是严格递增的 YYYY-MM-DD 有效日期。flow_m3 是当日处理量，须大于零。
- influent、effluent 各含下表全部六键，单位 mg/L。按进出水等流量估算。
- chemicals 为商品药剂数组，可空，每种 kind 每天最多一次。kg 为当日用量，yuan_kg 为元/kg。未列药剂按未投加处理。
- aeration_kwh 为当日曝气用电，wet_sludge_kg 为当日湿泥量，moisture_pct 为含水率百分数，范围 [0,100]。
- overrides 为可选对象，允许部分覆盖 effluent_mg_l、dose_mg_l 两个子对象中的单项上限，
  及同层 min_bod_cod、min_cod_tn、max_kwh_m3、max_kwh_kg_cod 四个数值。其余沿用默认。

## 拟议 / PENDING_POLICY_PARAM 参数与边界

|出水上限 mg/L|COD|BOD5|SS|NH3-N|TN|TP|
|---|---:|---:|---:|---:|---:|---:|
|1A|50|10|10|5|15|0.5|
|1B|60|20|20|8|20|1|

|kind|sodium_acetate|methanol|PAC|FeCl3|PAM|NaClO|
|---|---:|---:|---:|---:|---:|---:|
|用途|乙酸钠碳源|甲醇碳源|混凝除磷|混凝除磷|絮凝|消毒|
|投加上限 mg/L|100|50|80|60|2|15|

|指标|触发条件（等于限值不触发）|级别与 code|
|---|---|---|
|出水|高于对应上限|CRITICAL EFFLUENT_HIGH|
|含水率|高于所选上限|CRITICAL MOISTURE_HIGH|
|进出水冲突|出水高于进水，保留负去除量，即使出水未超限也触发|WARNING NEGATIVE_REMOVAL（严格模式返回 2）|
|进水可生化性、碳源不足筛查|BOD5/COD < min_bod_cod 默认 0.3 或 COD/TN < min_cod_tn 默认 4|WARNING RATIO_LOW|
|投加量|高于对应上限|WARNING DOSE_HIGH|
|曝气|kWh/m³ > max_kwh_m3 默认 0.5 或 kWh/kg COD 去除量 > max_kwh_kg_cod 默认 2|WARNING ENERGY_HIGH|
|去除率、进水比值、单位去除电耗|分母非正，该项返回 null，跳过该项比较|WARNING UNDEFINED|

## JSON 输出与计算

顶层 title、policy、disclaimer、grade 为字符串。limits 含合并后的 effluent_mg_l、dose_mg_l、上述四个标量及 moisture_limit_pct。
alerts 数组每项含 id、level、code、item（污染物、药剂、moisture_pct 或对应标量阈值键）。
数值输出为普通十进制字符串，最多 12 位小数，ROUND_HALF_UP 后去尾零，判定与汇总使用未舍入量。
days 逐日输出以下字段，Q 表示 flow_m3。

- id、date、flow_m3、aeration_kwh、wet_sludge_kg、moisture_pct 回显输入。
- pollutants 按污染物键列出 in_mg_l、out_mg_l、exceeded（布尔）、removal_pct（进出差÷进水×100）、
  removed_kg（进出差×Q÷1000，kg/d）。bod_cod、cod_tn 为两项进水比值。
- chemicals 按已填 kind 建对象，每项含 kg、yuan_kg、mg_l（kg×1000÷Q）、yuan（用量×单价）、yuan_m3（费用÷Q）。
  chemical_yuan 为药费合计，chemical_yuan_m3 为合计÷Q。吨水按 1 m³ 计，不折算有效成分。
- kwh_m3、kwh_kg_cod 为曝气电量分别除以 Q、COD 去除千克数。
- dry_kg = 湿泥量×(100−含水率)/100，dry_kg_10000m3 = dry_kg×10000÷Q。未计库存变化与回流。

## 资源索引

- `engine.py` 离线 CLI、演示台账及报告
- `test_engine.py` 边界、异常输入及命令行回归测试
