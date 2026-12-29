---
name: cnc-cutter-life
display_name: "数控刀具寿命与换刀成本"
version: "1.0.0"
description: "Replay observed edge histories and rank replacement intervals by cost per accepted part."
description_zh: "按刃口与材料累计切削分钟，回放实测磨损与废品记录，比较每合格件成本。"
---
# 数控刀具寿命与换刀成本

适用于工艺复盘、换刀周期初筛和成本核对。所有计费规则、候选间隔和阈值均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，须经专业人员复核，不作为最终审计结论或机床操作指令。

## 使用示例

在仓库根目录运行，Python 3.10+，仅标准库，离线使用。将以下示例保存为 input.json。

```json
{
  "edge_cost": 36, "scrap_cost": 15, "change_min": 4, "downtime_rate": "2.5",
  "wear_limit_mm": "0.30", "intervals_min": [20, 40],
  "edges": [
    {"edge_id": "E1", "history": [
      {"material": "钢A", "end_min": 20, "wear_mm": "0.12", "parts": 24, "scrap": 0},
      {"material": "钢B", "end_min": 40, "wear_mm": "0.30", "parts": 20, "scrap": 1}
    ]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

--demo 与 --input 路径必选其一。--format 可选 json 或 md（默认）。-h 或 --help 查看帮助。
正常返回 0，--strict-exit 遇任一 CRITICAL 返回 2，仅 WARN 仍返回 0。参数、文件或数据错误返回 1。
示例中 40 分钟合格 43 件，总计 61.00 元，每件 1.42 元，WARN，排在 20 分钟的 1.92 元之前。
内置演示另含 60 分钟超限，严格模式返回 2。

## 输入约定

UTF-8 JSON 对象，可带 BOM。各层字段全部必填，拒绝重复键和额外字段。
数值用普通十进制 JSON 数或字符串，至多 18 位整数、6 位小数，非负，负零归零。
不接受布尔、空白、科学计数法或非有限值。标识首字符为基本汉字（U+4E00 至 U+9FFF）或 ASCII 字母数字，
后续还可用下划线和短横线，总长 1 至 64，区分大小写。请先脱敏。

|字段|含义|
|---|---|
|edge_cost / scrap_cost|元每刃 / 元每废件（增量损失）|
|change_min / downtime_rate|每次换刀分钟 / 每分钟停机费（元）|
|wear_limit_mm|正数，磨损限值 mm|
|intervals_min|1 至 100 个互异正数，累计切削分钟，顺序不限|
|edges|1 至 500 个独立新刃周期对象|
|edges[].edge_id / history|唯一刃口标识 / 1 至 5000 条按时间排列的批次对象|
|history[].material / end_min|材料标识 / 从新刃起累计切削分钟，首值正且严格递增|
|history[].wear_mm|批末实测磨损 mm，允许测量回落|
|history[].parts / scrap|本批加工总件数（正整数，含废件）/ 本批废件数（整数，不超过总件数）|

## 回放与边界

每批从上批终点（首批从零）至本批终点，全段归入该材料。全历史按刃口和材料合计。
每个候选必须在每条刃口上有精确批末记录，缺点返回 1。只累计至该点（含），不插值或外推。
每条刃口在每方案计一个完整周期，含一次换刀。所有周期合并计算。

|条件|处理|
|---|---|
|刃口区间峰值低于限值|无磨损告警|
|等于限值|WARN，WEAR_AT|
|高于限值|CRITICAL，WEAR_OVER|
|合计合格件为零|CRITICAL，NO_ACCEPTED，单价为 null，置末|

刀具费 = 周期数 × 每刃费，停机费 = 周期数 × 换刀分钟 × 分钟费，废品损失 = 废件总数 × 每废件损失。
三项之和除以总合格件数（总加工数减总废件数）。按未舍入单价升序，同价或均无单价按间隔升序。
Decimal 精度 120，ROUND_HALF_UP，金额仅展示时各自保留两位，分项显示和可能有尾差。
严重告警方案保留作对照。材料组合、工况和样本差异会影响可比性，结果不预测未来寿命。

## JSON 输出

- 根对象含 title、policy、disclaimer（文本）、wear_limit_mm、cycles（周期数）及以下三个数组。
- exposure 每项含 edge_id、material、cutting_min（累计分钟），按输入首次出现顺序。
- ranking 每项含 interval_min、peak_mm（所有刃口最高磨损）、accepted（合格件）、scrap（废件）、
  tooling、scrap_loss、downtime、total、per_accepted（依次为刀具费、废品损失、停机费、合计、每合格件费用）、
  level（取最高等级 CRITICAL、WARN 或 OK）。
- alerts 每项含 interval_min、edge_id、level、code、peak_mm（该刃口区间峰值）。
  NO_ACCEPTED 的 edge_id 和 peak_mm 均为 null。无告警返回空数组。
- 数值均为十进制字符串，除金额外去除小数尾零。空值见上表。

## 资源索引

- engine.py 提供校验、回放、排名与中文报告。
- test_engine.py 提供边界、输入和命令行回归测试。
