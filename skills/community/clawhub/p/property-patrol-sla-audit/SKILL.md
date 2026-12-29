---
name: property-patrol-sla-audit
display_name: "物业/校园/园区安防消控与给排水多周期巡检漏检统计、闭环超时与月度考核扣分器"
version: "1.0.0"
description: "Audit monthly patrol windows, rapid scans, ticket SLAs and vendor deductions offline."
description_zh: "离线复核单供应商的小时、日、周、月巡检记录及工单响应和核验时效，计算月度扣分。"
---
# 巡检与闭环月报

用于物业、校园或园区月末对账。仅供辅助复核，非最终审计结论。疑似假巡检须核验证据，扣分须按合同确认。
下列所有窗口、时限、风险等级、计分参数和考核口径均为 **拟议 / PENDING_POLICY_PARAM**。

## 调用

在仓库根目录使用 Python 3.10+，只需标准库。将下方示例保存为 input.json 可运行第三条命令。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一，PATH 为 - 时读取标准输入。文件和标准输入均为 UTF-8，可带 BOM。
`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。输入或参数错误返回 1，错误写入标准错误。
成功默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，正常或仅 WARNING 返回 0。演示的严格模式返回 2。

## JSON 输入示例

```json
{
  "month": "2026-04",
  "policy": {"min_interval_sec": 60, "response_sec": 900, "fix_sec": 14400},
  "checkpoints": [
    {"id":"Pump","cycle":"monthly","first_at":"2026-04-02T08:00:00","window_sec":3600}
  ],
  "scans": [
    {"id":"S1","checkpoint_id":"Pump","inspector_id":"A","at":"2026-04-02T08:05:00"}
  ],
  "tickets": [
    {"id":"T1","discovered_at":"2026-04-02T08:05:00","responded_at":"2026-04-02T08:20:00","verified_at":"2026-04-02T12:05:00"}
  ]
}
```

示例两项比率均为 100.00%，扣分 0.00，得分 100.00，返回 0。

## 字段与校验

仅接受示例所列结构及下表的 policy 字段。除 policy 及其成员可省略外，字段均必填，拒绝重复键、多余字段。
代号均为区分大小写的字符串，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，各数组内 id 唯一。仅提交脱敏代号。
时间字符串统一使用同一固定时区的本月当地时间 YYYY-MM-DDTHH:MM:SS，精确到秒。

- month 为 YYYY-MM，须能表示下月首日。
- checkpoints 为非空数组。id 为点位，cycle 为 hourly、daily、weekly 或 monthly。first_at 为首窗起点，须在月初起首小时、首日、前七日或当月内。window_sec 为正整秒，至多一个周期。
- scans 为数组，可空。id 为扫码记录，checkpoint_id 引用已定义点位，inspector_id 为巡检员，at 须全表非递减，同秒按输入顺序。
- tickets 为数组，可空。id 为工单，discovered_at 为发现时间，responded_at 为响应时间，verified_at 为核验通过时间。后两项可为 null 表示尚未完成。必须先响应再核验，各环节可同秒。
- policy 为对象。数值接受普通十进制 JSON 数字或十进制字符串，整数部分最多八位，小数最多两位，拒绝指数、布尔值和非有限值。秒数均为 1 至 31536000 的整数，分值为 0 至 100，负零按零处理。响应时限不得超过闭环时限。

|policy 字段|拟议默认值|用途|
|---|---:|---|
|min_interval_sec|60|同人异点最短间隔秒数|
|response_sec|900|发现至响应秒数上限|
|fix_sec|14400|发现至核验秒数上限|
|missed_points|1|每个漏检窗口扣分|
|fast_points|5|每对快扫扣分|
|response_points|0.50|每单响应超时扣分|
|fix_points|2|每单闭环超时扣分|

## 边界与复算

从 first_at 每隔 3600、86400、604800 秒或当月天数对应秒数生成一次，直到下月零点前。窗口左闭右开，结束截至下月零点。月初首窗前无上月结转。每点每窗至多完成一次。

|判断|小于|等于|大于|
|---|---|---|---|
|扫码相对窗起点|未进入|有效|须早于结束|
|扫码相对窗终点|须已开始|本窗无效|本窗无效|
|同人相邻异点间隔对比下限|FAST_SCAN|正常|正常|
|发现后耗时对比各上限|未超时|未超时|对应超时|
|累计扣分对比 100|按实扣|扣 100|扣 100|

扫码按所在窗口判定，落入下一窗起点可计下一窗。窗口外每条 OUT_OF_WINDOW 为 WARNING，不直接扣分。
空窗 MISSED、快扫 FAST_SCAN、响应 RESPONSE_LATE 和核验 FIX_LATE 超时均为 CRITICAL，按次数独立累加，即使权重为零也告警。快扫包含窗外记录，仍保留有效窗完成量。满分 100 减封顶后扣分。
未完成环节计算到下月零点。完成率为完成窗数除以应检窗数。及时闭环率为按时核验数除以已核验及逾期未核验总数，独立于响应。无可考核工单返回 null。比率乘 100，百分数与总分、扣分按 ROUND_HALF_UP 保留两位。

## JSON 输出

所有数值以普通十进制字符串输出。Markdown 按月度考核、参数、点位、工单和风险提示展示。

- month、policy_tag、policy、disclaimer 分别为月份、拟议标记、补齐默认值的政策对象和免责声明。
- summary 含 expected、completed、completion_pct（应检、完成、完成率），timely_closed、assessed_tickets、timely_closure_pct（按时核验、纳入考核、及时闭环率），raw_deduction、deduction、score（原始扣分、封顶后扣分、得分）。
- counts 对象以 MISSED、OUT_OF_WINDOW、FAST_SCAN、RESPONSE_LATE、FIX_LATE 为键记录次数。
- checkpoints 数组每项含 id、expected、completed、missed（点位、应检、完成、漏检）。
- tickets 数组每项含 id、response_elapsed_sec、response_status、fix_elapsed_sec、fix_status。状态 ON_TIME 为按时完成，LATE 为超时完成，PENDING 为尚未完成且未超时，OVERDUE 为尚未完成且超时。
- alerts 数组每项含 level、code、id、message。level 为 WARNING 或 CRITICAL，code 对应 counts 的键，id 对应漏检点位、当前扫码或工单，message 为中文详情。

仅支持单月固定周期及本月新发现工单。跨月积压、节假日调班、停检豁免和设备时钟误差需单独复核。扫码记录无法证明到场或实际维修质量。
