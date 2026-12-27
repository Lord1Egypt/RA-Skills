---
name: syslog-audit-retention-check
display_name: 安全日志留存 180 天合规核验、NTP 时间漂移与关键操作审计字段完整性体检器
version: "1.0.0"
description: "Offline checks for log retention, coverage gaps, audit fields, clock drift and SHA-256 chain consistency."
description_zh: "离线核对日志留存区间、授时偏差、操作归属、字段完整率及哈希链。"
examples_zh:
  - "核验各系统日志是否覆盖拟议的 180 天并定位超过 24 小时的断档"
  - "检查关键操作是否缺字段、使用共享账号或出现时间回退"
---

# 安全日志留存与关键操作核验

适用于日志归档验收、授时巡检和关键操作抽查。仅供辅助核验，依据所交区间和样本，非最终审计或法律结论。全部阈值均为**拟议 / PENDING_POLICY_PARAM**，包括自定义值。180 天是演示基线，适用期限及日历口径须另行确认。

## 调用

在仓库根目录用 Python 3.10+ 执行。仅依赖标准库。以下第三条命令读取下方示例保存的 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径必选其一。--format 可选 json（默认）或 md。--strict-exit 仅在 CRITICAL 时将成功输出后的退出码改为 2。正常和仅 WARN 返回 0，输入或参数错误返回 1，错误写入 stderr。-h 或 --help 查看帮助。上面三条命令依次返回 2、0、0。

## 输入示例

```json
{
  "as_of": "2026-07-01T00:00:00Z",
  "policy": {"retention_days": 180, "gap_hours": 24, "warn_ms": 1000, "critical_ms": 5000},
  "systems": [{
    "system_id": "S1",
    "offset_ms": "-1000",
    "coverage": [{"start": "2026-01-02T00:00:00Z", "end": "2026-07-01T00:00:00Z"}],
    "records": [{
      "record_id": "R1",
      "timestamp": "2026-06-30T12:00:00Z",
      "actor_id": "U1",
      "src_ip": "192.0.2.1",
      "action": "授权",
      "target_resource": "X",
      "result": "成功"
    }]
  }]
}
```

本例跨度 180.000000 天、完整率 100.000000%，仅产生 NO_CHAIN，状态 WARN。

## 输入约定

UTF-8 JSON 对象，可含 BOM。拒绝重复键和未知键。除注明可选的字段外均必填。所有数组均须非空。

- 根对象含截止时刻 as_of、系统对象数组 systems 和可选对象 policy。policy 允许逐项覆盖下表四个参数。
- 系统含 system_id、offset_ms、coverage、records。offset_ms 为同一轮测量中本机相对同一授时源的有符号毫秒偏移。
- 数值接受普通十进制 JSON 数或字符串，整数部分 1 至 9 位，可带负号和 1 至 6 位小数。拒绝布尔、指数和非有限值。负零归零。
- coverage 是连续留存区间对象数组，每项含 start、end。按时间升序，start < end ≤ as_of，区间可相接、不可重叠。所有时刻均使用 UTC 字符串 YYYY-MM-DDTHH:MM:SSZ，Z 前可加小数点及 1 至 6 位小数。
- records 是按原始顺序提交的关键操作对象数组。每项必有 record_id。system_id 全局唯一，record_id 系统内唯一，均为 ASCII 字母开头的 1 至 64 位字母、数字、下划线或短横线字符串，区分大小写，排除任意大小写的 NaN、Inf、Infinity。
- 六个审计必填字段 timestamp、actor_id、src_ip、action、target_resource、result 接受字符串。为检测缺失，可省略、给 null 或纯空白（含空串）。非空 timestamp 必须是上述时刻，非空 src_ip 必须是无区域标识的 IPv4 或 IPv6 地址。
- 同一系统的记录全部提供 prev_hash 和 hash，或全部省略。均为 64 位小写十六进制字符串。首项 prev_hash 为 64 个字符 0，后续等于上条提交的 hash。移除本条 hash，保留 prev_hash 和原始字段（缺省不补值），以 Python json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')) 序列化，取 UTF-8 字节的 SHA-256 小写十六进制摘要作为 hash。

## 判定边界（拟议 / PENDING_POLICY_PARAM）

|参数及默认值|有效范围|判定|
|---|---|---|
|retention_days 180|大于 0 且不超过 3652059|末段结束减首段开始小于阈值触发 SHORT_RETENTION，等于或大于通过|
|gap_hours 24|大于 0|相邻区间缺口及末段至截止时刻逐一比较，超过触发 LOG_GAP，等于通过|
|warn_ms 1000|非负且小于 critical_ms|偏差不超过此值通过，超过且不超过严重阈值为 WARN|
|critical_ms 5000|大于 warn_ms|偏差严格超过此值为 CRITICAL|

一天按 86400 秒。跨度包含内部缺口，缺口独立核验。偏差分别检查单源偏移绝对值 NTP_OFFSET 与最大偏移减最小偏移 NTP_SPREAD（单源为零）。按未舍入值比较，展示保留六位的指标采用 Decimal ROUND_HALF_UP。

以下异常除 NO_CHAIN 为 WARN 外均为 CRITICAL，留存不足及超限断档亦为 CRITICAL。

- MISSING_FIELDS 表示任一必填字段缺失。完整率为非缺失字段数除以样本数的六倍再乘 100。非空共享账号仍计入已填。
- UNATTRIBUTED 表示 actor_id 缺失或去首尾空白、忽略大小写后完全匹配 root、admin、anonymous、unknown、-、匿名之一。其他字段的文本不参与账号识别。
- OUT_OF_ORDER 表示时间早于此前最大有效时间，允许同刻。OUTSIDE_COVERAGE 表示样本时刻不在任一闭区间内。缺时间跳过这两项。
- NO_CHAIN 表示无链证据。CHAIN_MISMATCH 表示前链或重算摘要不符。仅适用于从零起链的连续提交序列。未验证外部可信锚，无法排除整链重写或末尾截断。

## 输出

JSON 根对象包含以下字段。Markdown 展示相同核验结论、参数、系统指标和风险列表。

|字段|类型和含义|
|---|---|
|title、disclaimer、policy_tag、as_of|字符串，分别为固定标题、辅助核验声明、拟议标记、截止时刻|
|policy|对象，retention_days、gap_hours、warn_ms、critical_ms 均为实际使用的十进制字符串|
|status|最高等级 CRITICAL、WARN，无告警为 OK|
|max_source_drift_ms|最大源间时差，十进制字符串|
|systems|按输入顺序排列的系统结果数组|
|alerts|告警数组，无告警为空数组|

系统结果含 system_id 字符串，span_days、max_gap_hours、completeness_pct 分别是跨度天数、最大缺口小时数和百分数（六位小数字符串），offset_ms 为十进制字符串，record_count、present_fields、total_fields 为样本数、已填和应填字段数（整数），chain_supplied 为是否提供链的布尔值。

告警对象含 system_id（跨系统为 null）、level（WARN 或 CRITICAL）、code（上述代码）、message（中文说明），其余均为字符串。

工具不查询在线时钟、不读取原始日志库。覆盖区间由提交方提供，不从抽样频率推断断档。提交前应脱敏并按提交内容准备链证据。
