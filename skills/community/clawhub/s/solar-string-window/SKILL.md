---
name: solar-string-window
display_name: "光伏组串电压窗口选型"
version: "1.0.0"
description: "Screen PV series counts against cold open-circuit voltage and both endpoint MPPT windows."
description_zh: "按组件电压、带符号温度系数、温差和逆变器界限筛选串联片数，定位电压冲突与空区间。"
---
# 光伏组串电压窗口选型

适用于组件与逆变器初选、温差变化复算。全部参数及阈值均为拟议 / PENDING_POLICY_PARAM。
仅作辅助选型，不构成最终审核。须复核设备资料和现场工况。本工具未校核电流、功率、启动电压、容差或安全裕量。

## 使用示例

在技能目录运行。将下例保存为 input.json 或通过标准输入传入。

```json
{"cases":[{"id":"A","voc_v":50,"vmp_v":40,"voc_pct_c":"-0.25","vmp_pct_c":"-0.30","cold_delta_c":-40,"hot_delta_c":50,"dc_max_v":1100,"mppt_min_v":500,"mppt_max_v":900}]}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

必须二选一指定 `--demo` 或 `--input 路径`（`-` 读取标准输入）。`--format json|md` 默认 json。
成功返回 0，输入或命令行错误返回 1 并写入标准错误。加 `--strict-exit` 后任一 CRITICAL 返回 2，只有 WARNING 仍返回 0。
示例 A 的冷端开路上限为 20，冷热跟踪区间分别为 [12,20] 和 [15,26]，共同范围 [15,20]。
演示另含 B，其跟踪下限提高至 700 V，交集为空，严格模式返回 2。

## 输入

UTF-8 JSON 对象仅含非空数组 cases。每项仅含下表必填字段。拒绝重复键。
数值为 JSON 数字或普通十进制字符串（字符串可带正负号），整数部分 1 至 30 位，可带 1 至 18 位小数。
拒绝空白、指数、布尔值及非有限数，负零按零处理。

|字段|含义和约束|
|---|---|
|id|唯一、区分大小写，1 至 64 个 ASCII 字母、数字、下划线、连字符或汉字（一至龥）|
|voc_v, vmp_v|参考温度下单片开路和最大功率点电压，单位 V，0 < vmp_v ≤ voc_v|
|voc_pct_c, vmp_pct_c|对应带符号温度系数，单位 %/℃，-0.25 表示每升高 1℃ 变化 -0.25%|
|cold_delta_c, hot_delta_c|组件温度减参考温度，单位 ℃，冷端 ≤ 热端|
|dc_max_v, mppt_min_v, mppt_max_v|直流上限及跟踪下、上限，单位 V，0 < mppt_min_v ≤ mppt_max_v ≤ dc_max_v|

## 判定与边界

两端分别计算 V = 参考电压 × (1 + 系数 × 温差 / 100)。所有边界均用未舍入 Decimal 值。

|条件|结果|
|---|---|
|任一修正值 ≤ 0|CRITICAL NONPOSITIVE_VOLTAGE，每个异常值一条，停止该方案限串计算|
|均为正且同端跟踪电压 > 开路电压|CRITICAL VOLTAGE_CONFLICT，停止该方案限串计算|
|通过以上检查且热端开路 > 冷端开路|WARNING HOT_VOC_HIGHER，仍仅按冷端限串，须另核热端直流上限|
|冷端开路限制|向下取整 dc_max_v / 冷端开路电压|
|每端跟踪限制|下限向上取整 mppt_min_v / 该端跟踪电压，上限向下取整 mppt_max_v / 该端跟踪电压|
|两下限最大值 <、=、> 三上限最小值|分别得到闭区间、唯一片数、CRITICAL EMPTY_RANGE|

## 输出

JSON 顶层 title、policy、disclaimer 均为字符串，results 按输入顺序排列。每项包含：

- id 为输入标识。corrected_v 含 cold_voc、cold_vmp、hot_voc、hot_vmp，单位 V，字符串按 ROUND_HALF_UP 保留三位小数。
- cold_max 为冷端开路串数上限整数。cold_mppt、hot_mppt 为两个整数组成的数组 [下限,上限]，下限超过上限表示该端为空。停止限串计算时这三个字段均为 null。
- series 为共同正整数闭区间 [下限,上限]，空集或停止计算时为 null。
- alerts 为数组，无提示时为空。各项含字符串 level（WARNING 或 CRITICAL）、code 和中文 message。

Markdown 按方案列出修正电压、串数和提示。

## 资源索引

- `engine.py` 提供命令行计算和报告。
- `test_engine.py` 覆盖边界、输入校验、示例和退出码。
