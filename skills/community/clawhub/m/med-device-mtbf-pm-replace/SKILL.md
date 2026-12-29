---
name: med-device-mtbf-pm-replace
display_name: "医院大型医疗设备预防性维护（PM）准时率、MTBF/可用率 SLA 与折旧报废更新决策审计器"
version: "1.0.0"
description: "Audit fleet maintenance, uptime credits and repair economics from local JSON."
description_zh: "核对医学工程设备预防性维护、校准、电气安全、可靠性、合同抵扣与更新复核线。"
---
# 医疗设备维护与更新复核

适用于 CT、MRI、呼吸机、输液泵等设备的合同期复盘。仅供临床工程质量管理辅助参考，不构成监管认证、最终审计或报废批准。
所有阈值、风险分级处置和抵扣规则均为拟议 / PENDING_POLICY_PARAM，请按实际合同核对。
本工具依据维修经济性提示更新复核，不推算会计折旧、残值或法定使用寿命，不代替盘点、床位管理或临床判断。

## 使用示例

在技能目录运行。将下方示例保存为 UTF-8 的 fleet.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input fleet.json --format json --strict-exit
python -X utf8 engine.py --input fleet.json --format md --strict-exit
```

```json
{
  "as_of": "2026-06-30",
  "devices": [{
    "id": "MRI-A", "risk": "MEDIUM", "electrical": "PASS",
    "pm": {"due": "2026-06-20", "completed": "2026-06-19"},
    "calibration": {"due": "2026-07-01", "completed": null},
    "scheduled_hours": 200, "operating_hours": 175,
    "downtime_hours": 12, "repair_hours": 8, "failure_count": 2,
    "uptime_target_pct": 95, "credit_per_hour": "80.25",
    "acquisition_cost": 500000, "annual_repair_cost": 20000,
    "cumulative_repair_cost": 200000, "replacement_cost": 400000,
    "replace_threshold_pct": 50
  }]
}
```

示例可用率 94%，超停 2 小时，抵扣 160.50 元，仅触发 UPTIME_BREACH，严格模式返回 0。
演示数据含严重项，严格模式返回 2。--demo 与 --input 路径必选其一，--format 可选 json（默认）或 md。
使用 -h 或 --help 查看帮助。退出码与输出规则如下。

|结果|默认退出码|--strict-exit 退出码|输出|
|---|---|---|---|
|无预警或仅 WARN|0|0|标准输出完整报告|
|报告含任一 CRITICAL|0|2|标准输出完整报告|
|字段值冲突|1|2|标准错误提示冲突及设备序号，不生成报告|
|参数、文件、JSON、结构或单字段校验失败（含编号重复）|1|1|标准错误提示错误，不生成报告|

校验遇首个错误即停止。字段值冲突包括完成日晚于审计日、运行与停机小时之和超过排班小时、维修小时超过停机小时、零故障却有维修小时、年度维修费超过累计维修费。

## 输入约定

对象字段以示例为准，仅两个百分数参数可省略，拒绝多余或重复字段。日期均为有效 YYYY-MM-DD。
as_of 为审计日，devices 为 1 至 10000 台设备的数组，每台各报一个 PM 和一个校准任务。
数值可使用普通十进制 JSON 数或字符串，非负，整数部分为 1 至 15 位 ASCII 数字，禁止指数、布尔值和非有限值。字符串不得带空白或加号，可有前导零。
小时和百分数最多 6 位小数，所有金额（含 credit_per_hour）最多 2 位小数，failure_count 不允许小数点。按原始小数位数校验，末尾的零也计入，校验通过后负零按零处理。
例如 credit_per_hour 为 `0.00` 或 `"0.00"` 时有效，`0.000` 或 `"0.000"` 均无效。failure_count 为 `0` 或 `"0"` 时有效，`0.0` 或 `"0.0"` 均无效。

|设备字段|含义和校验|
|---|---|
|id|唯一脱敏编号，首位大写英文字母，共 1 至 32 位，仅 ASCII 大写字母、数字、下划线和短横线，拒绝 C0、DEL 和 C1 控制字符|
|risk / electrical|HIGH（高风险生命支持）、MEDIUM、LOW 之一；电气安全 PASS 或 FAIL|
|pm / calibration|due 应完成日，completed 实际完成日或 null，允许提前完成，不能晚于审计日|
|scheduled_hours / operating_hours / downtime_hours|同一合同期排班、实际运行、停机小时，排班为正，运行加停机不超过排班|
|repair_hours / failure_count|停机内故障维修小时与整数故障数，维修不超过停机，零故障须零维修小时|
|uptime_target_pct / replace_threshold_pct|拟议 / PENDING_POLICY_PARAM，均大于 0 且不超过 100，默认分别为 98、50|
|credit_per_hour|拟议 / PENDING_POLICY_PARAM，每超停一小时抵扣金额（元）|
|acquisition_cost / replacement_cost|购置原值与重置价（元），均为正|
|annual_repair_cost / cumulative_repair_cost|年度及累计维修费（元），年度不得超过累计|

## 输出与边界

JSON 根字段为 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer、as_of、rates、total_credit、devices、alerts。
rates 下 pm 和 calibration 均含 due（截至当日应完成数）、on_time（其中准时数）、on_time_pct（准时数除以应完成数乘 100，无到期任务为 null）。
其中 due 和 on_time 均为仅含十进制数字的 JSON 字符串。上例中 PM 的两项计数均为 `"1"`，校准的两项计数均为 `"0"`。
devices 按输入顺序保留 id、risk、electrical、uptime_target_pct、replace_threshold_pct、credit_per_hour，
pm 和 calibration 保留 due、completed 并增加 status。其余设备输出见表。alerts 每项含 id、level、code、message，无预警为空数组。

|条件或输出|规则（拟议 / PENDING_POLICY_PARAM）|
|---|---|
|未完成，due 早于、等于、晚于审计日|OVERDUE、DUE_TODAY、UPCOMING。仅 OVERDUE 报 PM_OVERDUE 或 CALIBRATION_OVERDUE，HIGH 为 CRITICAL，其他为 WARN|
|完成日早于或等于 due，或晚于 due|ON_TIME 或 LATE，后者报 PM_LATE 或 CALIBRATION_LATE（WARN）。未来到期任务即使提前完成也不计入本期|
|电气 FAIL|ELECTRICAL_FAIL，任意等级均 CRITICAL|
|mtbf_hours / mttr_hours|运行小时、维修小时分别除以故障数，零故障均为 null，仅作观察|
|uptime_pct|（排班减停机）除以排班乘 100，低于目标报 UPTIME_BREACH（WARN），等于或高于不报|
|excess_hours / credit|超停取零与停机减排班乘（1 减目标百分数除以 100）中的较大值，乘小时单价得抵扣。无整小时进位、封顶或豁免|
|service_cost_pct|年度维修费除以原值乘 100|
|repair_to_replacement_pct|累计维修费除以重置价乘 100，严格大于复核线报 REPLACE_REVIEW（WARN），等于或低于不报|

除计数和上述 null 情形外，JSON 数值结果均为定点字符串，金额保留两位小数，超停小时保留十四位小数，其他指标保留六位小数。
按未舍入值判定，ROUND_HALF_UP 舍入，total_credit 为逐台抵扣到分后求和。
Markdown 展示相同口径的中文摘要。风险提示和设备明细标题均用行内代码显示设备编号，保留下划线，便于区分 `A-12` 和 `A-_12_`。

## 资源索引

- engine.py 提供本地命令行、脱敏演示和报告。
- test_engine.py 在同一进程中用内存输入测试命令行入口，无需创建临时目录或启动子进程。运行 `python -X utf8 -m unittest discover -s . -p "test_*.py" -v`。
