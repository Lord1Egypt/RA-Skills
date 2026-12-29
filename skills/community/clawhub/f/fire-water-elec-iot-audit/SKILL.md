---
name: fire-water-elec-iot-audit
display_name: "消防火警/消火栓水压/电气火灾三类监测告警闭环、维保封停超期与隐患整改率审计器"
version: "1.0.0"
description: "Audit fire IoT readings, isolation permits, alarm verification, device availability and hazard closure."
description_zh: "按审计时点核对消防水压、电气读数、封停许可与时长，汇总告警核实、设备在线和隐患整改情况。"
---
# 消防火警/消火栓水压/电气火灾三类监测告警闭环、维保封停超期与隐患整改率审计器

适用于巡检快照复核、维保交接及告警台账复盘。仅作辅助筛查，不构成最终审计结论，不能替代现场核验。默认值和覆盖值全部为**拟议 / PENDING_POLICY_PARAM**，使用前须核对项目要求。演示数据为合成样本。

## 命令

Python 3.10+，仅标准库。在仓库根目录运行。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input snapshot.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
```

`--demo` 和 `--input <路径>` 必选其一，路径为 `-` 时读标准输入。UTF-8 JSON 可带 BOM。`--format json|md` 默认 md。可用 `-h` 或 `--help`。正常输出到 stdout，默认成功返回 0。启用 `--strict-exit` 后存在 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。参数或输入无效均返回 1，错误写入 stderr。

## 输入示例

以下内容可保存为 snapshot.json，与内置演示等价。

```json
{
  "as_of": "2026-04-02T12:00:00Z",
  "policy": {"verify_minutes": 3},
  "devices": [
    {"id":"F","kind":"detector","online":true},
    {"id":"Z","kind":"zone","online":false,
     "shield":{"start":"2026-04-01T11:00:00Z","end":null,"permit":null}},
    {"id":"H","kind":"hydrant","online":true,"static_mpa":"0.6","dynamic_mpa":"0.2"},
    {"id":"S","kind":"sprinkler","online":true,"static_mpa":"0.7","dynamic_mpa":"0.3"},
    {"id":"E","kind":"electrical","online":true,"current_ma":320,"temp_c":65}
  ],
  "alarms": [
    {"id":"A","device_id":"F","raised":"2026-04-02T10:00:00Z","verified":"2026-04-02T10:03:00Z"},
    {"id":"B","device_id":"E","raised":"2026-04-02T11:50:00Z","verified":null}
  ],
  "hazards": [
    {"id":"R","opened":"2026-04-01T10:00:00Z","closed":"2026-04-02T09:00:00Z"},
    {"id":"U","opened":"2026-04-02T11:51:00Z","closed":null}
  ]
}
```

## 输入约定

所有对象拒绝重复键和未知字段。未标可选的字段一律必填。编号为区分大小写的脱敏字符串，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，每个数组内 id 唯一。时间均为真实有效的 UTC 秒级字符串 `YYYY-MM-DDTHH:MM:SSZ`。每组时间满足开始 ≤ 结束 ≤ as_of，结束为 null 时按 as_of 计时。数值用普通非负十进制 JSON 数字或字符串，整数部分 1 至 9 位，小数如有为 1 至 9 位，可带负号的零统一为 0。拒绝布尔代数、指数、非有限数、空白和负值。

|位置|字段与类型|
|---|---|
|根对象|as_of 审计时点，devices 非空数组，alarms、hazards 数组可空，policy 可选对象，部分覆盖下表默认值|
|devices[]|id 编号，kind 枚举，online 布尔，shield 可选对象，另按 kind 要求读数|
|detector / zone|火警探测器 / 分区，无读数字段|
|hydrant / sprinkler|消火栓 / 喷淋，均须 static_mpa 静压、dynamic_mpa 动压，单位 MPa|
|electrical|current_ma 剩余电流 mA，temp_c 线缆温度 ℃，本模型限非负温度|
|shield|start 封停开始，end 恢复时间或 null；permit 可选许可编号，缺失、null、空串、纯空白均视为无许可。省略 shield 表示无封停记录|
|alarms[]|id 编号，device_id 引用 devices 的 id，raised 告警时间，verified 核实时间或 null|
|hazards[]|id 编号，opened 发现时间，closed 整改闭环时间或 null|

## 阈值与边界（拟议 / PENDING_POLICY_PARAM）

|policy 键|默认值|判定|
|---|---|---|
|hydrant_static_min / hydrant_static_max|0.1 / 1|消火栓静压闭区间|
|hydrant_dynamic_min / hydrant_dynamic_max|0.25 / 0.5|消火栓动压闭区间|
|sprinkler_static_min / sprinkler_static_max|0.1 / 1.2|喷淋静压闭区间|
|sprinkler_dynamic_min / sprinkler_dynamic_max|0.05 / 0.8|喷淋动压闭区间|
|current_max_ma / temp_max_c|300 / 70|各自小于或等于上限通过|
|mute_hours|24|封停秒数 > 小时数 × 3600 才超期|
|verify_minutes|3|已核实且耗时秒数 ≤ 分钟数 × 60 才计入达成数|

下限可为零且不得超过上限，上限和时限须为正。范围倒置、时间冲突、重复编号和引用不存在均为无效输入。比较使用原值，不先舍入。离线、封停均保留读数检查。封停许可和时长分别判定，包括已恢复的记录。

## 输出

JSON 根对象包含 title（标题）、as_of（原时点）、policy_status（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）、policy（上表全部键，值为去除无效尾零的十进制字符串）、online、verification、closure 和 alerts。Markdown 展示同一时点、声明、风险、指标和阈值。

三个指标对象均含 count（达成数，整数）、total（总数，整数）、pct（百分数十进制字符串，不含百分号，Decimal ROUND_HALF_UP 保留两位，分母为零时 null，Markdown 显示无样本）。

- online 为在线条目数除以全部设备条目数，分区也计一条。
- verification 为按时核实数除以全部告警数，仍在时限内的待核实告警也在分母内。
- closure 为 closed 非空数除以全部隐患数。

alerts 为数组，无异常时为空。每项 id 为关联记录编号，level 为严重性，code 为代码，message 为说明，均为字符串。按设备、告警、隐患及各自输入顺序输出。

|level|code|触发条件与编号来源|
|---|---|---|
|CRITICAL|STATIC_MPA / DYNAMIC_MPA|设备静压 / 动压低于下限或高于上限|
|CRITICAL|CURRENT_MA / TEMP_C|设备剩余电流 / 温度超过对应上限|
|CRITICAL|NO_PERMIT / MUTE_EXPIRED|设备封停缺许可 / 超期|
|WARNING|OFFLINE|设备离线|
|WARNING|VERIFY_LATE / VERIFY_PENDING|告警超过时限（含未核实） / 时限内未核实|
|WARNING|HAZARD_OPEN|隐患未闭环|

示例依次得到在线率 80.00%、按时核实率 50.00%、整改闭环率 50.00%，4 条 CRITICAL、3 条 WARNING，严格模式返回 2。

## 局限

每个设备仅接收一组读数和至多一次封停。在线率是时点占比。告警以核实为完成节点，隐患单独按闭环时间统计。仅核对许可编号是否提供及格式，不验证审批真实性、传感器校准、读数新鲜度或台账完整性。无样本不能证明达标。
