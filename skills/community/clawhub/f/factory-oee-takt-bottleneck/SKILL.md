---
name: factory-oee-takt-bottleneck
display_name: "制造产线 OEE（时间开动率/性能/良率）、节拍时间（Takt Time）与瓶颈工位产能核算器"
version: "1.0.0"
description: "Audit three-factor OEE, six losses, takt, line balance and parallel capacity for a single product."
description_zh: "用单品种汇总数据复核设备综合效率、六大损失、需求节拍、工位平衡与并行配置。"
---
# 适用场景

离散制造、SMT 或半导体产线的班次复盘与需求试算。仅为辅助核算工具，不构成最终审计结论或交付承诺。
OEE 默认参考线 85% 和自定义下限均为拟议 / PENDING_POLICY_PARAM，须按项目确认。

## 使用示例

在本技能目录执行，Python 3.10+，仅标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input shift.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 md，
`--strict-exit` 使含 CRITICAL 的报告返回 2。正常、仅 WARNING 或未开严格模式的有效报告返回 0。
输入或参数错误返回 1，仅向 stderr 写入诊断。`-h` / `--help` 显示帮助。
演示为虚构数据，S2 超节拍且 OEE 低于下限，首条命令返回 2。

将下列内容作为 UTF-8 文件 shift.json（可带 BOM）。示例 OEE 为 85%，节拍 10 秒，B 为瓶颈，返回 0。

```json
{
  "planned_s": 1000,
  "breakdown_s": 50,
  "setup_s": 30,
  "minor_stop_s": 10,
  "ideal_cycle_s": "10",
  "total_count": 90,
  "good_count": 85,
  "startup_rejects": 2,
  "available_s": 1000,
  "customer_demand": 100,
  "oee_floor_pct": 85,
  "stations": [{"id": "A", "cycle_s": 8}, {"id": "B", "cycle_s": 10}]
}
```

## 输入约束

仅接受上述对象结构，只有 oee_floor_pct 可省略。拒绝重复键、额外字段和布尔数值。
字段名和字符串值均不得含控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码出的控制字符。
数值为普通十进制 JSON 数或字符串，整数部分 1 至 13 位，小数最多 6 位，不接受指数、空格、正号或非有限值。
范围 0 至 1000000000000，负零归零。时间单位为秒，计数单位为件，计数必须为整数。

|字段|口径|
|---|---|
|planned_s|正计划生产时间，已扣除计划休息|
|breakdown_s、setup_s|互斥的故障与换型停机，合计小于计划生产时间|
|minor_stop_s|运行内微停，小于运行时间|
|ideal_cycle_s|正理想单件周期|
|total_count、good_count、startup_rejects|正总产量、良品数、启动不良数，后两者之和不超过总产量|
|available_s、customer_demand|需求窗口正可用时间和正需求量，可与历史 OEE 窗口独立|
|oee_floor_pct|0 至 100，百分数|
|stations|1 至 1000 个对象，各含唯一且区分大小写的 id（ASCII 字母开头，后接最多 31 个 ASCII 字母、数字、下划线或短横线）和正单件周期 cycle_s|

## 输出与判定

JSON 根对象包含下列字段。数值均为无指数十进制字符串，百分数按 0 至 100 标度，异常值不截断。
百分比和节拍用 Decimal、ROUND_HALF_UP 保留最多六位小数，去掉小数末尾的零。
仅当正节拍按六位小数舍入为零（小于 0.0000005 秒/件）时，JSON 与 Markdown 均从原值舍入到最多十八位小数。
例如 `available_s="0.000001"`、`customer_demand=1000000000000` 时，`line.takt_s` 为 `"0.000000000000000001"`。
判定和取整均使用未舍入值。请直接读取 `over_takt`、`min_parallel` 和 `min_headcount`，避免用显示节拍反算。

- skill_id 固定为 156_factory_oee_takt_bottleneck，policy 为拟议 / PENDING_POLICY_PARAM，disclaimer 为辅助工具声明，oee_floor_pct 为采用的下限。
- run_s = planned_s − breakdown_s − setup_s。令 N = ideal_cycle_s × total_count。
- availability_pct、performance_pct、quality_pct 分别为运行时间/计划时间、N/运行时间、良品数/总产量的百分数。
- oee_pct 为三个未舍入比率乘积的百分数，等于 100 × ideal_cycle_s × good_count / planned_s。
- losses 含 total_s（计划时间减理想良品时间）和 pareto 数组。每项含 code、seconds、share_pct、cumulative_pct，按秒数降序，同值依下表顺序。零损失仍列六项，占比和累计占比均为零。
- line 含 takt_s（available_s / customer_demand）、capacity（可用时间除以最大周期向下取整）、bottleneck_ids（所有最大周期工位，按输入顺序）、balance_pct（周期和除以工位数与最大周期的乘积，转百分数）。
- line.min_headcount 为周期和除以节拍向上取整，line.dedicated_positions 为各站 min_parallel 之和。line.stations 数组逐项含 id、cycle_s、capacity（可用时间除以该站周期向下取整）、min_parallel（周期除以节拍向上取整，含原站）、over_takt（布尔值）。
- alerts 为数组，每条含 level、code、message，正常为空。Markdown 以中文展示风险、效率、损失与工位明细。
- Markdown 在超节拍提示、瓶颈列表和工位表中将每个工位 id 单独用行内代码标记，保留下划线等原始字符。JSON 中的 id 和提示文本均不加此标记。

|损失 code|秒数|
|---|---|
|breakdowns|breakdown_s|
|setup_changeover|setup_s|
|minor_stops|minor_stop_s|
|reduced_speed|run_s − N − minor_stop_s|
|startup_rejects|启动不良数 × 理想周期|
|production_scrap|其余不良数 × 理想周期|

|比较|小于|等于|大于|
|---|---|---|---|
|N 与 run_s|继续检查微停|继续检查微停|CRITICAL PERFORMANCE_OVER_100|
|N + 微停 与 run_s（仅 N 未超限）|有降速损失|无降速损失|CRITICAL MINOR_STOP_CONFLICT|
|OEE 与拟议下限|WARNING OEE_BELOW_FLOOR|通过|通过|
|各站周期与节拍|通过|通过|CRITICAL TAKT_EXCEEDED|

前两行发生冲突时 losses 为 null，效率仅供排查，仍检查需求。
模型假设各站串行、初始每站一个席位、一人一席、并行可线性扩容。人数下界假设工作可任意拆分。
产能按稳态毛产出估算，不计首件等待、返工、混流、额外停机或良率折减。仅接收汇总量，不核验事件时序或停机重叠。

## 资源索引

- `engine.py` 离线计算与报告入口
- `test_engine.py` 标准库单元测试，在同一进程内调用 CLI 入口并检查退出码和输出
