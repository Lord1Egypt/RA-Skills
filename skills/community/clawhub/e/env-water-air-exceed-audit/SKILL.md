---
name: env-water-air-exceed-audit
display_name: "水质/废气/噪声在线监测因子超标倍数计算、数据有效率与缺失率合规审计器"
version: "1.0.0"
description: "Audit hourly water, exhaust and noise readings for exceedances, gaps and constant runs by station."
description_zh: "按站点逐因子核算超标倍数、pH 越界幅度、有效率与缺失率，定位连续超标及恒值异常。"
---
# 在线监测小时数据审计

适用于监测报表复核、缺报排查和传感器巡检。所有限值、有效率底线、连续超标和恒值阈值均为**拟议 / PENDING_POLICY_PARAM**，示例完全虚构。仅作辅助筛查，不构成最终审计结论或行政认定。使用前请核对适用标准、监测周期、数据质控和单位。

## 运行

Python 3.10+，仅标准库。在仓库根目录运行以下命令。将下方 JSON 保存为 input.json 可运行文件示例。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。路径为 `-` 时读取标准输入。输入为 UTF-8 JSON，可带 BOM。`--format json|md` 默认 json，md 输出中文报告。`-h` 或 `--help` 查看帮助。正常输出到 stdout，退出 0。加 `--strict-exit` 时 CRITICAL 返回 2，OK 和 WARNING 返回 0。输入或参数错误写入 stderr，返回 1。

## 输入示例

```json
{
  "start": "2026-01-01T00:00",
  "end": "2026-01-01T04:00",
  "floor_pct": 75,
  "constant_hours": 3,
  "stations": [
    {
      "id": "S_A",
      "factors": [
        {
          "factor": "COD",
          "upper": "50",
          "readings": [
            {"time": "2026-01-01T00:00", "value": 50},
            {"time": "2026-01-01T01:00", "value": "55"},
            {"time": "2026-01-01T02:00", "value": 60},
            {"time": "2026-01-01T03:00", "value": null}
          ]
        },
        {
          "factor": "pH",
          "lower": 6,
          "upper": 9,
          "readings": [
            {"time": "2026-01-01T00:00", "value": "5.9"},
            {"time": "2026-01-01T01:00", "value": 6},
            {"time": "2026-01-01T02:00", "value": 9},
            {"time": "2026-01-01T03:00", "value": "9.1"}
          ]
        }
      ]
    }
  ]
}
```

示例严格模式退出 2。COD 有效率 75.000000%，缺失率 25.000000%，连续超标 2 小时，倍数依次为 0.100000 和 0.200000。pH 两次越界，偏差各为 0.1，无连续超标。

## 输入约束

仅接受下列字段，除注明可选外均必填。拒绝重复键。数值接受普通十进制 JSON 数字或字符串，整数部分 1 至 12 位，小数最多 9 位，非负，负零归零。拒绝科学计数、布尔值及非有限数。

|层级|字段与约束|
|---|---|
|根对象|start、end 为统一时间基准的整点 YYYY-MM-DDTHH:00，start < end。stations 为非空数组|
|根对象可选|floor_pct 为百分数，范围 (0,100]，默认 75，可填 90。constant_hours 为至少 2 的整数，默认 3|
|stations 每项|id 为区分大小写的唯一代号，首字符英文字母，其余可用英文字母、数字、下划线、短横线，共 1 至 32 位。factors 为非空数组|
|factors 每项|factor 站内唯一。COD、NH3-N 用 mg/L，SO2、NOx、PM 用 mg/m³，dB 用 dB，pH 无量纲。upper 为正。仅 pH 必填 lower，满足 0 ≤ lower < upper ≤ 14。readings 为可空数组|
|readings 每项|time 与 start 同格式，位于 [start,end)，因子内严格递增。value 为读数或 null，pH 支持 0 至 14|

## 判定边界

|条件|结果|
|---|---|
|单上限读数 < 或 = upper|无超标记录|
|单上限读数 > upper|EXCEED，倍数为 (读数 − upper) / upper|
|pH < lower 或 > upper|EXCEED，记录距相应边界的绝对偏差，不计算倍数。等于任一边界或位于区间内均正常|
|连续越界 ≥ 2 小时|CONSECUTIVE，每段只报一次，pH 切换越界方向仍连续|
|连续相等读数 ≥ constant_hours|CONSTANT，含全零，按十进制数值比较，每段只报一次|
|有效率 < floor_pct|LOW_VALIDITY|
|有效率 ≥ floor_pct 且有缺失|MISSING，级别 WARNING|

其余告警均为 CRITICAL。无告警为 OK。按因子、站点、总体逐级取最高级别。每因子应采小时数为 end 与 start 的整点差。漏报与 null 均记缺失并中断两种连续段。非空合法读数计有效，包括超标和疑似恒值，未自动剔除。有效率与缺失率分别为有效、缺失小时数除以应采小时数再乘 100。按未舍入值判定，百分数和倍数以 Decimal ROUND_HALF_UP 保留六位小数，微小超标请看精确分式。

## JSON 输出

|位置|字段|
|---|---|
|根对象|title、policy、disclaimer 为标题、参数标记和声明。start、end、floor_pct、constant_hours 为生效参数，consecutive_hours 固定为 2，expected_hours 为每因子应采小时数，status 为总体级别，stations 为站点数组|
|stations 每项|id、status、factors 因子数组|
|factors 每项|factor、unit、lower（非 pH 为 null）、upper、valid_hours、missing_hours、validity_pct、missing_pct、exceed_hours、status、alerts（上表代码数组）、violations、episodes、constants 三个明细数组|
|violations 每项|time、value、direction（HIGH 或 LOW）、deviation（正偏差幅度）、exact_ratio（偏差/上限的未约分字符串）、multiple（倍数）。pH 后两项为 null|
|episodes 每项|start、end 为首末超标整点，均包含，hours 为持续小时数|
|constants 每项|start、end、hours 同连续段口径，另有 value 为恒值|

小时数均为 JSON 整数，其他非空数值均为十进制字符串。状态与时间均为字符串。明细无记录时返回空数组。

仅处理已统一时区、单位和口径的小时数据，不校正夏令时，不推算停运豁免，不做折算浓度或等效声级计算。dB 倍数只表示输入数值的相对差，不表示声能比。恒值需结合设备记录人工复核。
