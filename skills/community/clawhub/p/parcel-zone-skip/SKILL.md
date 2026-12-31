---
name: parcel-zone-skip
display_name: "包裹越区注入盈亏平衡"
version: "1.0.0"
description: "Optimize parcel injection by zone under whole-truck dispatch fees."
description_zh: "按分区邮资差与整车费用测算越区注入件量、保本点和净节省。"
---
# 包裹越区注入盈亏平衡

适用于同一批次、各区可混装且可拆分的包裹。每件占一个车位，车辆同价同容量，
余件直发。仅供辅助测算，不构成最终审计结论或调度指令。
费率、车容、车费及告警判据均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录运行，Python 3.10+，只依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input` 必选其一。演示中发车至少亏损 120.00 元。
`--format` 可选 json 或 md，默认 md。输入或参数错误返回 1，错误写入标准错误。
正常输出返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仍输出完整报告。

示例 input.json

```json
{
  "truck_capacity": 100,
  "dispatch_fee": "60.00",
  "zones": [
    {"zone_id": "B", "count": 70, "direct_rate": "4.50", "injection_rate": "4.00"},
    {"zone_id": "A", "count": 80, "direct_rate": "6.00", "injection_rate": "4.00"}
  ]
}
```

建议 A 选 80 件、B 选 20 件，1 车节省邮资 170.00 元，扣费净节省 110.00 元，无告警。

## 输入约定

UTF-8 JSON 对象，可带 BOM。上述字段全部必填，禁止额外字段和重复键。
数值为非负普通十进制 JSON 数字或字符串，整数部分 1 至 30 位，小数部分可省略，
如有则 1 至 12 位。允许负零，禁止布尔、指数、非有限数、正号与空白。

|字段|含义|
|---|---|
|truck_capacity|正整数，每车件数|
|dispatch_fee|每车固定费用，元|
|zones|非空对象数组|
|zone_id|区分大小写的唯一非空字符串，禁止首尾空白、C0、DEL、C1、行段分隔符及孤立代理码位|
|count|该区件量，非负整数，允许小数部分全零|
|direct_rate / injection_rate|直发 / 注入单件邮资，元|

## 规则与边界

单件差额为直发减注入。仅选正差额且有件量的区，按差额降序、同差额按区号 Unicode 升序。
固定件量时优先取差额最大的包裹，累计节省邮资减去向上取整车数乘车费即净节省。
车费不变时正差额使净节省递增。每区检查区末和区内首末满车点，重合只算一次。
中间满车点每步等额增加“车容 × 本区单件差额 − 车费”，因此端点覆盖最大值及最少车数。
同净节省优先少车，包含零车直发基线。比较使用未舍入值。

|最佳非空候选净节省|建议|告警|
|---|---|---|
|无候选|直发|WARNING / NO_POSITIVE_LOAD|
|小于零|直发|CRITICAL / DISPATCH_LOSS|
|等于零|直发|WARNING / BREAK_EVEN|
|大于零|按最优件量注入|无|

## 输出约定

JSON 根对象包含以下字段。所有数值均为字符串，件量和车数无小数，金额按元独立
ROUND_HALF_UP 保留两位，零不带负号。分项显示值相加可能有尾差，极小亏损可显示为 0.00。

- title、policy、disclaimer 分别为标题、拟议标记、辅助工具声明。
- truck_capacity、dispatch_fee 为车容和每车费用。
- zones 为排序后的数组，每项含 zone_id、count、unit_savings（单件差额）、
  potential_postage（全区差额，可负）、selected_count（建议注入件数）、avoided_postage（选中件节省邮资）。
- candidates 为按累计件量递增的非空候选方案数组，recommended 为建议方案对象。
  每个方案含 load（累计件量）、trucks（车数）、avoided_postage（节省邮资）、
  dispatch_cost（总车费）、net_savings（净节省）。
- alerts 为告警数组，每项含 level、code、message，无告警时为空数组。

Markdown 展示建议方案、告警、分区测算和候选表。不含时效、分拣成本或异型件约束，不核验报价真实性。

## 资源索引

- `engine.py` 命令行引擎与内置演示
- `test_engine.py` 边界、穷举对照与命令行测试
