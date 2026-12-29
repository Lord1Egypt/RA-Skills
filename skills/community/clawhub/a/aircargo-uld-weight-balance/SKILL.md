---
name: aircargo-uld-weight-balance
display_name: "航空货运集装器（ULD）载重平衡、体积重计费核对与舱位重心（CG）包线安全审计器"
version: "1.0.0"
description: "Offline Decimal checks for ULD build-up, pivot billing, hold limits and cargo-only CG."
description_zh: "核对航空货运组板清单、体积重与超基重费用，检查舱位限重、货载重心包线和合板机会。"
---
# 航空货运 ULD 辅助预检

仅供航空货运规划辅助预检。仅计算清单货载重心，非全机重心，非认证签派载重平衡表，不能作为最终审计或放行依据。
适用于组板、分舱或对账复核。所有限值、费率、计费口径和合板阈值均为**拟议 / PENDING_POLICY_PARAM**，示例为虚构参数。
须另行核实机型、站位、载荷包线和承运人合同。未计空机、燃油、旅客、局部集中载荷、轮廓、系留、危险品或公路运输。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 manifest.json 后运行第三条。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input manifest.json --format json --strict-exit
```

`--demo` 和 `--input PATH` 必选其一。PATH 为 UTF-8 JSON 文件（可带 BOM），`-` 从标准输入读取。
`--format json|md` 默认 md。无效输入或参数返回 1，错误写入标准错误。有效输入默认返回 0。
加 `--strict-exit` 后任一 CRITICAL 返回 2，纯 WARNING 或无提示返回 0。演示含两级风险。用 `-h` 或 `--help` 查看帮助。

```json
{
  "holds": {
    "forward": {"arm_m": 8, "max_kg": 3000},
    "aft": {"arm_m": 14, "max_kg": 1500},
    "bulk": {"arm_m": 16, "max_kg": 800}
  },
  "envelope": {"lemac_m": 7, "mac_m": 5, "forward_pct": 15, "aft_pct": 30},
  "low_cube_pct": 60,
  "ulds": [{
    "id": "U1", "type": "LD3", "hold": "forward",
    "tare_kg": 80, "net_cargo_kg": 920, "max_gross_kg": 1500,
    "floor_area_m2": 2, "max_floor_kg_m2": 750,
    "length_cm": 150, "width_cm": 150, "height_cm": 120, "capacity_m3": 4,
    "pivot_kg": 800, "pivot_fee": 2000, "over_rate": 3, "billed_fee": 2360
  }]
}
```

示例应得总毛重 1000 kg、力矩 8000 kg·m、重心 8 m（20% MAC）、利用率 67.5%、应付 2360、空告警列表，退出 0。

## 输入约束

字段与示例完全一致，仅 low_cube_pct 可省略（默认 60，闭区间 0 至 100）。拒绝重复键和额外字段。
数值可用 JSON 数字或匹配 `-?[0-9]{1,18}([.][0-9]{1,9})?` 的字符串。禁止布尔、指数、非有限值、空白和控制字符。负零按零处理。

- holds 固定三个舱，未用舱也要提供。arm_m 为同一基准向后增加的有符号力臂，前舱小于后舱。max_kg 为正。
- envelope 中 lemac_m 是平均气动弦前缘坐标，mac_m 为正弦长。forward_pct、aft_pct 为有符号货载包线百分数，前限严格小于后限。
- ulds 为 1 至 10000 条。id 区分大小写且唯一，限 1 至 48 个 ASCII 字母、数字、下划线或短横线。type 限 LD3、LD7、PMC、PAG。hold 必须对应 holds 中的键。
- 皮重、净货重、额定毛重、有效接触面积、地板上限、等效货物长宽高、可用容积均为正。皮重不得超过额定毛重，货物体积不得超过容积。
- 基重 pivot_kg、包基费 pivot_fee、超重每公斤费率 over_rate、账单 billed_fee 非负，金额使用同一币种，账单必须为整分。

## 规则与边界

令 V 为三边厘米数乘积，G 为皮重加净货重。各舱按同一力臂汇总所属 G。总力矩为各舱毛重乘力臂之和，除以总毛重得 cg_m。
重心百分数为 (cg_m − lemac_m) × 100 / mac_m。按未舍入值判定，等于限值通过。

|检查|触发条件|结果|
|---|---|---|
|毛重|G > max_gross_kg|CRITICAL ULD_OVERLOAD|
|平均地板载荷|G / floor_area_m2 > max_floor_kg_m2|CRITICAL FLOOR_OVERLOAD|
|舱位|舱毛重 > max_kg|CRITICAL HOLD_OVERLOAD|
|重心|低于前限或高于后限|CRITICAL CG_FORWARD 或 CG_AFT|
|账单|账单与应付相差至少一分|CRITICAL BILL_CONFLICT|
|合板候选|V × 100 / (1000000 × capacity_m3) < low_cube_pct|WARNING LOW_CUBE，仅提示人工复核|

体积重为 V / 6000 kg。计费重取净货重和体积重较大者，超基重取计费重减基重与零的较大者。
应付为包基费加超基重乘费率，仅最终应付按 ROUND_HALF_UP 到分。无额外进位、税费或附加费。

## JSON 输出

所有数值均为普通十进制字符串，去掉小数末尾零。除法比值展示按 ROUND_HALF_UP 保留至多 9 位小数。

- 根字段 policy、disclaimer、low_cube_pct、envelope（同输入结构）、total_weight_kg、total_moment_kg_m、cg_m、cg_pct_mac、holds、ulds、alerts。
- holds 保留三个舱名，每舱含 arm_m、max_kg、gross_kg、moment_kg_m。
- ulds 按输入顺序，逐条含 id、type、hold、gross_kg、max_gross_kg、floor_kg_m2、max_floor_kg_m2、volume_m3、capacity_m3、utilization_pct、volumetric_kg、chargeable_kg、pivot_kg、over_kg、expected_fee、billed_fee、difference（账单减应付）。
- alerts 为数组，每条含 level、code、target（编号、舱名或 cargo）、message。无告警为空数组。

## 资源索引

- `engine.py` 提供离线命令行、脱敏演示和报告。
- `test_engine.py` 覆盖公式边界、输入校验与命令行退出码。
