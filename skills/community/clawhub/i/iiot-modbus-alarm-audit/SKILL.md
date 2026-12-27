---
name: iiot-modbus-alarm-audit
display_name: 工业物联网多协议点位表校验、分级报警阈值冲突与误报核销复算器
version: "1.0.0"
description: Offline Decimal checks for Modbus and MQTT points, alarm limits, false alarms, maintenance mutes and gateway heartbeat gaps.
description_zh: 离线校验工业物联网点表，复算误报率，检查维护旁路与七天心跳间隔。
examples_zh:
  - 检查寄存器重叠和四级报警倒挂
  - 按传感器复核误报核销与超时旁路
---

# 工业物联网多协议点位表校验、分级报警阈值冲突与误报核销复算器

适用于点表交付检查、报警台账复核和网关周报筛查。仅供辅助筛查，不构成最终审计结论或现场调参授权。全部默认值、输入阈值与判定口径均为拟议 / PENDING_POLICY_PARAM。

## 调用

Python 3.10+ 标准库，在本目录执行。输入源二选一，默认 json，可用 -h 或 --help 查看帮助。

~~~sh
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
~~~

有效报告返回 0。加 --strict-exit 时出现 CRITICAL 返回 2，只有 WARNING 仍返回 0。参数、文件、编码或输入结构无效时向标准错误输出提示并返回 1。

## 输入示例 sample.json

~~~json
{
  "policy": {"false_pct": "5", "mute_s": 1800, "scale_min": "0.000001", "scale_max": 1000000},
  "gateways": [{"id": "G1", "timeout_s": 60, "max_gap_s": 60}],
  "sensors": [{
    "id": "P1", "gateway": "G1", "protocol": "MODBUS_TCP",
    "unit": 1, "area": "holding", "address": 65534,
    "data_type": "UINT32", "scale": "0.01", "sample_s": 10,
    "limits": {"min": -20, "LL": -20, "L": 0, "H": 80, "HH": 100, "max": 100},
    "alarms": 20, "false_alarms": 1, "mute_s": 1800
  }]
}
~~~

示例返回 0，sla_ok 为 true，false_pct 为 "5.00"，alerts 为空。演示数据另含网关超时、阈值相等、维护超窗及误报率预警。

## 输入约束

UTF-8 JSON 对象，允许 BOM。拒绝重复键、多余字段、缺失必填字段。数值接受 JSON 数或十进制字符串，整数部分 1 至 15 位，小数可省略或为 1 至 9 位，仅 ASCII 数字，可带前置负号。拒绝布尔、指数、非有限值和空白。整数按数值判定。除 limits 和 scale 可带负值外各数非负。

- 顶层可选 policy 对象，各键可省略，默认值见示例。false_pct 为百分数 0 至 100，mute_s 为允许的秒数，0 < scale_min ≤ scale_max。
- gateways 和 sensors 为必填数组，各 1 至 10000 项。id 为 1 至 64 位英文字母、数字、下划线或短横线组成的字符串，各数组内唯一，区分大小写。
- 网关必填 id、正数 timeout_s（离线秒数）、max_gap_s（连续七天内最大心跳间隔秒数，含窗口两端空档，0 < 值 ≤ 604800）。
- 点位必填 id、gateway（已有网关 id）、protocol、data_type（非空白字符串）、scale、正数 sample_s、limits（示例六个数值字段，均按同一工程单位）、alarms 与 false_alarms（同期报警总数与已核销误报数，整数）、mute_s（当前连续维护旁路秒数，未旁路填 0）。
- MODBUS_RTU 或 MODBUS_TCP 另必填 unit、address（非负整数，地址从 0 起）、area（holding 或 input）。MQTT 仅另必填 topic（非空白发布主题，最多 65535 个 UTF-8 字节，无 +、#、C0/C1 控制符和 DEL）。

## 判定边界

除 FALSE_RATE 为 WARNING 外，表中违规均为 CRITICAL。

|代码|规则|
|---|---|
|DATA_TYPE|仅 INT16、UINT16 占 1 个寄存器，INT32、UINT32、FLOAT32 占 2 个，FLOAT64 占 4 个。MQTT 沿用类型集合。未知类型跳过宽度相关检查|
|UNIT_RANGE、ADDRESS_RANGE|从站 1 至 247，起点及末地址均在 0 至 65535 内|
|REGISTER_OVERLAP|按协议、网关、从站、区分组。占用区间含末地址，相邻允许。每个地址记录首位占用者，后续点按占用者合并提示|
|TOPIC_DUPLICATE|假设单一消息空间，跨网关按主题原文精确比较，保留大小写和空格|
|SCALE_RANGE|缩放系数必须落在拟议闭区间内|
|SAMPLE_TIMEOUT|采样秒数 ≥ 网关超时秒数|
|HEARTBEAT_SLA|最大间隔 > 超时秒数，等于时达标|
|LIMIT_ORDER、PHYSICAL_RANGE|要求 min ≤ LL < L < H < HH ≤ max，独立检查量程有效及四项均在范围内|
|MUTE_OVERRUN|旁路秒数 > 拟议窗口，等于时允许|
|COUNT_CONFLICT|误报数大于总数时暂停复算，零总数且零误报仅提示无样本|
|FALSE_RATE|误报数 × 100 > 总数 × 上限时建议复校。误报率为误报数 × 100 / 总数，仅展示按 ROUND_HALF_UP 保留两位|

## JSON 输出

顶层 title、policy_tag、disclaimer 为字符串，policy 为补全后的四个参数。所有业务数值输出定点字符串，负零归零。数组按输入顺序处理。

- gateways 各项含 id、timeout_s、max_gap_s、sla_ok（布尔）。
- sensors 各项含 id、gateway、protocol、alarms、false_alarms、false_pct（百分数，无样本或计数冲突为 null）、mute_s、advice（误报复核建议）。
- alerts 各项为字符串字段 level（CRITICAL 或 WARNING）、scope（gateway 或 sensor）、id、code、message。无风险为空数组。

仅处理脱敏汇总数据，无法核实日志完整性、核销证据或实测在线率。每个网关标识代表独立通信端点，不识别别名映射。无网络访问、自动调参或设备写入。
