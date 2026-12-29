---
name: ts-anomaly-gap-season-audit
display_name: "业务与运维时间序列缺失时间戳断档、季节性基线偏离与 IQR/MAD 异常点确定性审计器"
version: "1.0.0"
description: "Audit one UTC stream for gaps, conflicts, flatlines, robust outliers and seasonal shifts."
description_zh: "对单条业务指标、遥测或传感器序列复核采样完整性、恒值、离群点与同期偏移。"
---
# 时间序列审计

适用于指标断报、设备卡值、突升突降和周期性漂移排查。仅为辅助工具，不构成最终审计结论，须人工复核。
全部策略阈值（含默认值和覆盖值）均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在本技能目录中运行，第三条命令读取保存为 sample.json 的下方示例。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

```json
{
  "start": "2026-01-01T00:00:00Z",
  "end": "2026-01-01T00:15:00Z",
  "cadence": "5m",
  "season": "week",
  "policy": {"flat_points": 3},
  "records": [
    {"id": "a", "ts": "2026-01-01T00:00:00Z", "value": "10.25"},
    {"id": "b", "ts": "2026-01-01T00:10:00Z", "value": 11},
    {"id": "c", "ts": "2026-01-01T00:15:00Z", "value": 12}
  ]
}
```

示例应采 4 点，可用 3 点，缺少 00:05 的 1 点，仅 GAP，返回 0。
演示含断档、离群点、持续偏移及恒值，以上两条演示命令依次返回 2、0。
`--demo` 与 `--input <路径>` 二选一。可选 `--format json|md` 默认 json。
有效输入默认返回 0，指定 `--strict-exit` 时有 CRITICAL 返回 2，否则 0。
参数或输入无效返回 1，错误写入标准错误。帮助用 `-h` 或 `--help`。

## 输入

UTF-8 JSON 对象，可带 BOM。拒绝未知字段、重复键、布尔数值、非有限数和指数记法。

|字段|规则|
|---|---|
|start, end|必填，闭区间 UTC 整分钟 YYYY-MM-DDTHH:MM:00Z，终点不早于起点且与起点相差整数个步长|
|cadence|必填，1m、5m、1h 或 1d，网格以 start 为锚点|
|records|必填，按到达顺序的 1 至 100000 个对象，每个仅含必填 id、ts、value|
|id|唯一字符串，首位英文字母，后续仅英文字母、数字、下划线或连字符，总长 1 至 64|
|ts|同 start 格式，须在区间内|
|value|有符号读数，可为负。十进制 JSON 数或字符串，绝对值 ≤ 10^15，小数最多 12 位。字符串整数部分 1 至 16 位，仅允许可选负号与可选小数部分|
|season|可选，day、week（默认）、month、year，取前一天、前七天、上月或上年同刻|
|policy|可选对象，仅允许下表五项，各自可省略|

## 判定边界

|拟议 / PENDING_POLICY_PARAM|默认|触发条件|
|---|---:|---|
|flat_points|5|连续相等点数 ≥ 阈值，FLATLINE，CRITICAL|
|drift_points|3|连续同向超带点数 ≥ 阈值，DRIFT，WARN|
|band_pct|20|非负，绝对差 × 100 严格大于同期绝对值 × 阈值，零基线时任意非零差超带|
|iqr_k|1.5|正数，严格低于 Q1 − k × IQR 或高于 Q3 + k × IQR|
|z_limit|3.5|正数，修正 Z 绝对值严格大于阈值|

两项点数限 2 至 100000 的 JSON 整数，其余三项沿用 value 的数值格式及精度。
按输入相邻时间倒退报 OUT_OF_ORDER，偏网格报 OFF_GRID。同刻与首值相等报 DUPLICATE，
异值报 CONFLICT（CRITICAL），其余采样告警均为 WARN。相同值只计一次，冲突时刻整体排除。
网格上无记录才计缺失，含首尾，连续缺失合为 GAP。偏网格点不填补空缺。
按时间升序仅用网格内无冲突点分析，不插值。断档或不可用点切断连续区间。

全窗中位数取排序中点或中间两点均值，MAD 为绝对中位偏差的中位数。
至少 4 个可用点才判离群，奇数样本去掉中点后两半各取中位数得到 Q1、Q3，IQR = Q3 − Q1。
IQR 为零仍按围栏比较。修正 Z = 0.6745 × (读数 − 中位数) / MAD，MAD 为零跳过此法。
任一法命中报一条 OUTLIER（WARN）。判定用未舍入乘积，展示 Z 用 ROUND_HALF_UP 至多 6 位。
同期只查窗内上一周期同槽，不存在的日期、缺测、冲突均跳过并切断偏移，不跨月末补齐。
短窗口可能无同期匹配，正常周期波动也可能被全窗统计标记。工具不推断故障原因。

## JSON 输出

- title、policy_tag、disclaimer 为标题、策略标记和免责声明。policy 回显合并后的五项策略。
- start、end、cadence、season 为实际窗口与周期。expected、received、usable、missing、matched 分别为应采、原始、可用、缺失、可匹配同期的点数。critical 为是否存在严重告警的布尔值。
- stats 含 median、mad、q1、q3、iqr、lower、upper，后两项为围栏。无样本全部为 null，不足四点仅前两项有值。
- alerts 数组各项含 level、code。OUT_OF_ORDER、OFF_GRID、DUPLICATE、CONFLICT 另含 ts、id。GAP 另含 start、end、count。OUTLIER 另含 ts、value、methods（IQR 和/或 MAD 数组）、modified_z（不可算为 null）。
- episodes 数组每项含 level、code（FLATLINE 或 DRIFT）、start、end、count、peak_ts、peak_value、peak_delta。区间含两端。峰值按绝对差最大、并列取最早，保留有符号差值，恒值对全窗中位数，偏移对同期。
- 点数为整数，其他数值为普通十进制字符串，去除小数末零，负零归零。Markdown 按时间轴、统计、告警和区间展示。

## 资源索引

- `engine.py` 为 Python 3.10+ 标准库离线入口。
- `test_engine.py` 为单元与命令行测试。
- `SKILL.md` 为字段、示例与判定说明。
