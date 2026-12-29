---
name: hospital-or-bed-nurse-audit
display_name: "医院手术室接台周转、病床使用率与护患比/排班合规核验器"
version: "1.0.0"
description: "Audit OR turnover, inpatient bed use and acuity-weighted RN staffing by shift."
description_zh: "核验首台准点率、接台瓶颈、病床使用率和分班次加权护患比。"
---
# 医院运营辅助核验

适用于运营复盘和排班复核。仅作医院运营辅助核验，不构成临床建议或最终审计结论。
全部阈值、权重和法定下限映射均为**拟议 / PENDING_POLICY_PARAM**。
请先按适用规定复核参数。工具不验证法条、资质、人员跨班重复或数据真实性，不做病历质控或编码审核。

## 使用示例

在技能目录运行 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
两种格式的退出码和输出规则相同。演示含严重预警，下例无预警。

|结果|默认退出码|加 `--strict-exit`|输出|
|---|---|---|---|
|无预警或仅有 WARN|0|0|stdout 输出报告|
|含 CRITICAL|0|2|stdout 输出报告|
|出院人次为零且出院住院日合计为正，构成数值冲突|1|2|仅向 stderr 报错|
|参数、文件、结构或字段值无效（如出院人次为布尔值）|1|1|仅向 stderr 报错|

```json
{
  "blocks": [
    {"id":"B1","start":"08:00","end":"12:00","cases":[
      {"id":"C1","scheduled":"08:00","in":"08:00","out":"09:00"},
      {"id":"C2","scheduled":"09:30","in":"09:30","out":"12:30"},
      {"id":"C3","scheduled":"11:30"}
    ]}
  ],
  "wards": [
    {"id":"W1","days":30,"available_bed_days":300,"inpatient_bed_days":240,
     "discharges":40,"discharged_stay_days":200}
  ],
  "shifts": [
    {"id":"S1","unit":"ICU","active_rn":3,
     "groups":[{"patients":4,"weight":1},{"patients":1,"weight":"1.5"}]}
  ],
  "patients_per_rn":{"ICU":2}
}
```

示例首台准点率 100.00%，黄金时段使用率 87.50%，平均接台 30.00 分钟，加班 0.50 小时，
取消率 33.33%。床位使用率 80.00%，平均住院 5.00 日，间隔 1.50 日。加权 5.5 人需 3 名 RN。

## JSON 输入

字段按上例，除特别注明外均必填。拒绝额外键和重复键。每个数组 1 至 1000 项。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义后得到的字符。
所有 id 为全局唯一脱敏编号，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`。
数值接受普通十进制 JSON 数字或字符串，非负且不超过 999999999，整数部分最多九位，小数最多六位。
除 weight 与 patients_per_rn 中的值外均须为整数值。拒绝布尔、指数、非有限值，负零归零。

- blocks 每条为独立手术室单日记录。start、end 是黄金时段，时间均为同日 24 小时制 HH:MM，起点早于终点。
  cases 按 scheduled 严格递增。in、out 表示实际入室、出室，必须成对出现，均省略表示取消。
  实际病例按序进行，时长为正，不能重叠。跨日数据不支持。
- wards 每条为一个病区的统计期。days 为正观察天数，available_bed_days 为正开放床日，
  inpatient_bed_days 为实际占用床日，discharges 为出院人次，discharged_stay_days 为这些出院者的完整住院日合计。
  允许跨统计期住院。无出院时合计须为零，否则报数值冲突。两项均为零时，平均住院日和床位周转间隔均无分母。
- shifts 每条为一个单元的一个班次。unit 限 ICU、NICU、General、ER。active_rn 为实际在岗注册护士人数。
  groups 按互斥护理强度组给出 patients 人数及正数 weight 权重，空班可填一组零人。
- patients_per_rn 可选，按上述单元名部分覆盖每名 RN 可承担的加权人数正上限，
  拟议默认分别为 2、2、8、4。比值方向为患者数除以 RN 数。

## 输出与边界

JSON 顶层含 title、policy、disclaimer、patients_per_rn（完整生效配置）、operating 对象、
wards 和 shifts 数组、alerts 数组。Markdown 展示相同指标。数值均为十进制字符串，
配置、人数和加权人数保留精确值，其余指标用 ROUND_HALF_UP 保留两位。分母为零返回 null，表中为 —。
使用未舍入量判断风险。

|输出字段|计算口径|
|---|---|
|operating.fcots_pct|首例实际入室不晚于自身计划的记录数 / 有实际病例的手术室记录数 × 100|
|prime_utilization_pct|所有实际占室与各自黄金时段交集分钟之和 / 总黄金分钟 × 100|
|avg_turnover_min|同记录相邻实际病例入室与上例出室之差合计 / 间隔数，跳过取消|
|overtime_hours|实际占室晚于 end 的分钟合计 / 60，不计空档|
|cancelled_pct|取消例数 / 全部计划例数 × 100|
|wards[].id、occupancy_pct|病区编号、占用床日 / 开放床日 × 100|
|alos_days、interval_days|出院者完整住院日合计 / 出院人次、（开放床日 − 占用床日）/ 出院人次，超容保留负值|
|shifts[].id、unit、active_rn|班次编号、单元、在岗人数|
|weighted_patients、required_rn、rn_per_weighted_patient|Σ(人数 × 权重)、加权人数 / 单元上限向上取整、在岗人数 / 加权人数|

alerts 每项含 level、code、id。接台取后一例编号或“总计”，其他取病区或班次编号。无预警返回空数组。
JSON 原样保留编号。Markdown 的病区、排班和风险提示表均用行内代码显示 id（含“总计”），
保留下划线，确保渲染或复制后仍能区分 `S-A` 和 `S-_A_`。

|拟议条件 PENDING_POLICY_PARAM|level|code|
|---|---|---|
|单次或平均接台 >30 且 ≤45 分钟|WARN|TURNOVER|
|单次或平均接台 >45 分钟|CRITICAL|TURNOVER|
|使用率 >95% 且 ≤100%|CRITICAL|CROWDED|
|使用率 >100%|CRITICAL|OVER_CAPACITY|
|观察期 ≥90 日且使用率 <70%，仅表示期间均值偏低|WARN|LOW_USE|
|在岗人数 < 最低人数|CRITICAL|RN_SHORTAGE|

其余情况不报警。单次与总计分别报告，使用率各档互斥。

## 资源索引

- `engine.py` 提供离线 CLI、演示与报告。
- `test_engine.py` 提供 unittest 边界、示例及进程测试。
