---
name: health-checkup-trend-audit
display_name: "体检报告人群百分位分层、跨年度连续恶化指标预警与危急值随访闭环核验器"
version: "1.0.0"
description: "Offline Decimal cohort percentiles, annual trend screening and critical follow-up SLA checks."
description_zh: "对脱敏年度体检记录进行分层统计、连续越界趋势筛查和危急值随访时限核验。"
---
# 体检报告人群百分位分层、跨年度连续恶化指标预警与危急值随访闭环核验器

仅作辅助数据筛查，不构成医学诊断或最终审计结论。所有界限、分层、趋势规则和时限均为**拟议 / PENDING_POLICY_PARAM**。示例为虚构数据，无临床含义。仅输入脱敏代号，同一指标须事先统一单位、检测口径和适用参考范围。

## 调用

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json 后可运行文件示例。

~~~sh
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
~~~

必选且互斥的来源为 `--demo` 或 `--input <路径>`，路径 `-` 读取标准输入。支持 UTF-8 和 UTF-8 BOM。`--format json|md` 默认 json。`-h` 或 `--help` 显示帮助。有效输入通常退出 0，加 `--strict-exit` 时仅 CRITICAL 退出 2，仍输出完整报告。文件、参数或数据无效退出 1，错误写入 stderr。

## 输入示例

```json
{
  "notify_hours": "0.5",
  "recheck_hours": 24,
  "markers": [
    {"marker":"LAB_A","critical_low":2,"low":4,"high":8,"critical_high":12,"delta":1}
  ],
  "subjects": [
    {"subject":"S01","birth_year":1985,"sex":"F","records":[
      {"marker":"LAB_A","reported_at":"2022-04-01T08:00:00Z","value":6},
      {"marker":"LAB_A","reported_at":"2023-04-01T08:00:00Z","value":8},
      {"marker":"LAB_A","reported_at":"2024-04-01T08:00:00Z","value":12,
       "notified_at":"2024-04-01T08:30:00Z","rechecked_at":"2024-04-02T08:00:00Z"}
    ]}
  ]
}
```

示例整体 WARNING，三组各一人，2024 年异常率 100.00%，UP 趋势一条，两项随访均 OK。

## 输入契约

对象禁止重复键、未知字段及 null。下列字段除注明可选外均必填。数组均非空。数值接受非负普通十进制 JSON 数或字符串，整数部分 1 至 12 位，小数最多 6 位，负零归零。拒绝布尔、指数及非有限值。代号匹配 `[A-Z][A-Z0-9_]{0,15}`，禁止连续 11 位数字及 NAN、INFINITY。

|层级|字段与约束|
|---|---|
|根|notify_hours、recheck_hours 为小时数，0 < notify_hours ≤ recheck_hours。markers、subjects 为对象数组|
|markers 元素|marker 为唯一指标代号。数值 critical_low < low < high < critical_high。delta 为非负年变化绝对阈值|
|subjects 元素|subject 为唯一受检代号，birth_year 为正 JSON 整数，sex 为 F 或 M，records 为对象数组|
|records 元素|marker 已配置，value 为数值，reported_at 为报告时间。同人同指标按报告年严格递增，每年最多一条，可交错不同指标|
|危急记录可选|notified_at 为通知时间，rechecked_at 为复查时间。可独立省略，非危急记录禁止附带。所有时间为真实有效的 UTC 整秒 YYYY-MM-DDTHH:MM:SSZ，已有事件按报告、通知、复查顺序非递减|

## 规则与边界

|项目|确定性口径|
|---|---|
|分层|报告年减出生年须在 0 至 120，按 0-9、10-19 等十岁段分组，最后为 120-120。按年、指标、年龄段起点、性别升序，仅输出有样本的组|
|百分位|升序零基位置 (人数−1)×p/100，相邻值线性插值，不舍入。单人组五项均为原值|
|异常率|value < low 或 value > high 计异常，等于参考端点正常。异常人数占比乘 100 后 ROUND_HALF_UP 保留两位。单项异常本身不升级|
|连续趋势|同人同指标至少连续三个自然年，每年上升量或每年下降量均严格大于 delta，等于、低于、反向或缺年中断该方向。UP 从 ≤ high 到 > high，DOWN 从 ≥ low 到 < low。按方向取截至每个末年的最长连续段，满足即报一条 WARNING，已在同侧越界起步不报|
|危急值|value ≤ critical_low 或 ≥ critical_high，含等号。逐条检查，不要求有历史记录|
|随访|两项均自报告起按实际秒差比较，早于或等于时限为 OK，超过为 LATE，缺失即 MISSING，不推测是否仍在窗口内。任一非 OK 即 CRITICAL|

## 输出

JSON 顶层字段如下。Markdown 展示相同参数、等级与三类结果，空数组显示无记录。

- title、policy、disclaimer 为标题、拟议标记和用途声明。level 按 CRITICAL、WARNING、OK 由高到低取最高级，未命中为 OK。
- notify_hours、recheck_hours 和 markers 回显配置，markers 元素含 marker、critical_low、low、high、critical_high、delta。
- cohorts 数组元素含 year、marker、age_band、sex、count、abnormal、abnormal_pct、P10、P25、P50、P75、P90。count 为人数，abnormal 为异常人数，abnormal_pct 不含百分号。
- trends 数组元素含 subject、marker、direction（UP 或 DOWN）、start_year、end_year、start_value、end_value、level（WARNING）。
- followups 数组元素含 subject、marker、value、reported_at、notified_at、rechecked_at、notified_at_status、rechecked_at_status、level（OK 或 CRITICAL）。缺失时间为 null，状态见上表。
- 年份与人数为 JSON 整数，其余标量除 null 外均为字符串，十进制数用定点表示。年龄仅为年度估算，不校正生日，不补齐缺年，不验证随访凭证真实性。小样本结果须按数据权限管理。
