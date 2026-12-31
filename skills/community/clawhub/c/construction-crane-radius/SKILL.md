---
name: construction-crane-radius
display_name: "塔吊幅度载荷表余量复核"
version: "1.0.0"
description: "Check horizontal reach and remaining capacity against a supplied tower crane chart without interpolation."
description_zh: "由水平偏移求幅度，按给定载荷表向上选档，扣除构件毛重与索具重量，提示越界、容量回升和超载。"
---
# 塔吊幅度载荷表余量复核

适用于同一设备工况下的表值核算。表值与预警规则均为拟议 / PENDING_POLICY_PARAM。
仅供辅助复核，不构成最终审核或吊装许可。请核实原始载荷表、设备工况和全部吊重。
不核验表源，不推定额外载荷、动载系数或安全储备。OK 仅表示本次数值检查未触发提示。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```json
{
  "chart": [
    {"radius_m": 10, "capacity_kg": 5000},
    {"radius_m": 20, "capacity_kg": 3500}
  ],
  "lifts": [
    {"id": "甲", "dx_m": -12, "dy_m": 9, "component_kg": "3000.5", "rigging_kg": 100}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

首条命令得到需求幅度 15 m，选档 20 m，容量 3500 kg，总重 3100.5 kg，余量 399.5 kg，状态 OK，退出 0。
后两条使用同一脱敏演示，分别退出 2 和 0。

--demo 和 --input 路径二选一。--format 可选 json（默认）或 md。-h 或 --help 显示帮助。
成功生成报告默认退出 0。指定 --strict-exit 后有 CRITICAL 退出 2，仅 WARNING 或无预警退出 0。
参数、文件或输入无效时向标准错误输出诊断，退出 1。

## JSON 输入

UTF-8（可带 BOM）对象。下列字段全部必填，拒绝多余字段和重复键。
数值可用 JSON 数字或同形字符串，限普通十进制，可带负号，整数部分 1 至 18 位，无多余前导零，
小数部分可省略或为 1 至 6 位。拒绝布尔、空白、指数和非有限数，负零按零处理。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括转义后的控制字符。

|位置|字段与约束|
|---|---|
|根对象|chart、lifts 各为 1 至 10000 个对象的数组|
|chart 每行|radius_m 幅度（米）严格递增且为正，capacity_kg 容量（千克）为正|
|lifts 每行|id 为唯一字符串，区分大小写，1 至 64 个英文字母、数字 0–9、下划线、连字符或汉字 U+4E00 至 U+9FFF|
|同上|dx_m、dy_m 为相对回转中心的正交水平偏移（米），允许正负和零|
|同上|component_kg 为本吊次构件合计毛重（千克），须为正且不含另列索具，rigging_kg 为索具重量（千克），不得为负|

## 边界与规则

需求幅度为 √(dx_m² + dy_m²)。以平方值精确比较，区间内选首个大于或等于需求的档位，不插值。
总重为构件毛重加索具重量，余量为所选容量减总重。判定先于展示舍入。

|条件|结果|
|---|---|
|相邻容量下降或持平|可继续查表|
|任一容量较前档回升|每处报 CRITICAL RISING_CAPACITY，整表暂停选档，所有吊次为 CRITICAL，仍检查越界|
|需求小于首档或大于末档|CRITICAL OUT_OF_RANGE，当前吊次不选档|
|需求等于表列幅度，含首末档|表无冲突时取该档|
|余量大于零|OK|
|余量等于零|WARNING ZERO_MARGIN|
|余量小于零|CRITICAL OVERLOAD|

## JSON 输出

根对象含 title（标题）、policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）、
results（按输入顺序的吊次对象数组）、alerts（先表后吊次的预警数组，无预警为空数组）。

|对象|字段|
|---|---|
|results 每项|id、component_kg、rigging_kg 对应输入，demand_m 为需求幅度，total_kg 为总重，status 为 OK、WARNING 或 CRITICAL|
|同上|selected_m、capacity_kg、margin_kg 依次为选档幅度、容量、余量，未选档时均为 null|
|alerts 每项|level 为 WARNING 或 CRITICAL，code 见边界表，lift_id 为吊次 id（整表问题为 null），message 为中文说明|

输出量值均为十进制字符串，按 ROUND_HALF_UP 保留至多六位小数，去掉小数末尾零。JSON 中的吊次 ID 保留原值。

## Markdown 输出

吊次明细表和风险提示均用行内代码显示吊次 ID，保留下划线，便于区分 `__A__` 与 `A`。
未选档的空值显示为 —，整表预警标为“整表”。没有预警时，风险提示区显示“无预警”。

## 资源索引

- engine.py 提供命令行、Decimal 计算与双格式报告。
- test_engine.py 在同一进程内运行标准库 unittest 测试，校验命令行退出码、两种报告和文档示例。
