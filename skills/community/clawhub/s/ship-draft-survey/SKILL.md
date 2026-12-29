---
name: ship-draft-survey
display_name: "船舶水尺计重货量复核"
version: "1.0.0"
description: "Check cargo mass from two corrected drafts, tabulated displacement, water densities and deductions."
description_zh: "根据初末测修正水尺、排水量表、水密度及扣除量复核装卸货量，提示水尺越界及扣除冲突。"
---
# 船舶水尺计重货量复核

适用于已完成水尺修正、需要复算两次净重差的装卸作业。仅作辅助工具，须人工复核，不构成最终审计结论。
未确认阈值均为拟议 / PENDING_POLICY_PARAM。本工具没有额外容差或行业阈值。

## 使用示例

在技能目录运行，使用 Python 3.10+。将下列数据保存为 UTF-8 文件 input.json（支持 BOM）。

```json
{
  "reference_density": "1.025",
  "table": [
    {"draft_m": 5, "displacement_t": 8200},
    {"draft_m": 6, "displacement_t": 10200},
    {"draft_m": 7, "displacement_t": 12300}
  ],
  "initial": {"id": "A", "corrected_draft_m": 5.5, "observed_density": "1.025", "deductions_t": 450},
  "final": {"id": "B", "corrected_draft_m": "6.5", "observed_density": 1.02, "deductions_t": 390}
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件初测净重 8750 吨，末测净重 10805.122 吨，装货 2055.122 吨。内置演示末测越界。
--input 和 --demo 必选其一。--format 取 json 或 md，默认 md。--help 显示帮助。
有效报告默认退出 0。加 --strict-exit 后有 CRITICAL 退出 2，其余退出 0。参数或输入错误向标准错误流报错，退出 1。

## JSON 输入

示例中所有键均必填，不接受多余键或重复键。数值可用 JSON 数字或普通十进制字符串，
整数部分 1 至 24 位，可附小数点和 1 至 12 位小数，仅用半角数字。两种写法均禁止科学计数法。
不接受布尔值、非有限值或带空白的数值字符串。负零按零处理。字段名和字符串值均不得包含 C0、DEL 或 C1 控制字符。

|字段|含义与约束|
|---|---|
|reference_density|表的参考密度，正数，t/m³|
|table|至少两行的数组，每行 draft_m 为水尺（m），displacement_t 为排水量（t），两列均为正且严格递增|
|initial、final|初测、末测对象，按字段指定时序，调用方核实时序|
|各测次 id|区分大小写的唯一字符串，1 至 64 位英文字母、数字、短横线或下划线|
|各测次 corrected_draft_m、observed_density|已修正水尺（m）、实测水密度（t/m³），均为正数|
|各测次 deductions_t|该次扣除量合计（t），非负|

## 计算与边界

对相邻表点 (x₁,y₁)、(x₂,y₂)，水尺 x 对应排水量为 y₁ + (y₂ − y₁) × (x − x₁) / (x₂ − x₁)。
修正排水量为插值排水量 × 实测密度 / 参考密度。净重为修正排水量减扣除量。
按未舍入值比较和作差，计算结果按 ROUND_HALF_UP 舍入至 0.001 吨。

|条件|处理|
|---|---|
|正水尺低于表下限或高于上限|CRITICAL，DRAFT_OUT_OF_RANGE，不外推，该次三项计算值为空|
|等于表点（含首尾）或位于两点间|取表值或线性插值|
|扣除量小于或等于修正排水量|净重为正或零|
|扣除量大于修正排水量|CRITICAL，DEDUCTION_CONFLICT，该次净重为空|
|任一净重为空|净重变化和货量均为空，保留另一测次结果|

## JSON 输出

数值均为去除小数末尾零的十进制字符串，零为 "0"，无法计算的值为 null。

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助工具声明，均为字符串|
|reference_density、draft_min_m、draft_max_m|参考密度、表内水尺下限与上限|
|initial、final|各自保留输入四字段，增加 interpolated_t（插值排水量）、adjusted_t（密度修正排水量）、net_t（净重）|
|net_change_t、cargo_mass_t|末测净重减初测净重（正装负卸）、差值绝对值，单位 t|
|alerts|数组，每项有 level（CRITICAL）、id（测次）、code（见边界表）、message（中文说明），均为字符串。正常时为空数组|

## Markdown 输出

测次明细表和风险提示均用行内代码原样显示测次 ID，保留下划线，使 `_A_` 与 `A` 清晰可辨。
无法计算的值显示为“暂停计算”。没有告警时，风险提示显示“未发现冲突”。

## 使用限制

不校验船表来源，不代算纵倾、挠曲等水尺修正，需人工确认密度单位、扣除项完整性及净重变化原因。

## 资源索引

- engine.py 提供命令行计算及报告。
- test_engine.py 覆盖边界、异常输入及命令行验证。
