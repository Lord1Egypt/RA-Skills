---
name: slo-error-budget-burn-calc
display_name: "SRE / Prometheus / Grafana SLO 错误预算、多窗口燃烧率告警阈值与停机额度测算器"
version: "1.0.2"
description: "Offline Decimal calculator for SLO allowances, dependency availability, burn alerts and release freezes."
description_zh: "按滚动窗口测算失败额度、等效停机时间、双窗口告警与发布冻结风险。"
---
# SLO 错误预算与燃烧率

适用于 SRE 目标评审、Prometheus / Grafana 告警设计和发布前检查。
全部策略、目标和阈值均为**拟议 / PENDING_POLICY_PARAM**。仅作辅助测算，不构成最终审计结论。

## 使用示例

在技能目录下使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。可选 `--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。
有效输入默认退出 0。加 `--strict-exit` 时有 CRITICAL 退出 2，仅 WARNING 或无预警退出 0。
参数或输入无效时向标准错误输出诊断，退出 1。演示严格模式预期退出 2。

以下为 input.json，严格模式退出 0。30 天允许失败 100 次，剩余 60%，等效停机 43.2 分钟，预计再过 45 天耗尽。
快燃烧阈值为 1.44%，在全量失败情景下检测边界为 51.84 秒，恢复后 295.68 秒复位。

```json
{
  "target_pct": "99.9",
  "incident_error_pct": 100,
  "dependencies": {
    "mode": "parallel",
    "members": [{"id":"node_a","slo_pct":99},{"id":"node_b","slo_pct":99}]
  },
  "windows": [{"days":30,"good":99960,"total":100000}]
}
```

## 输入约定

UTF-8 JSON 对象，可含 BOM。各层对象均按解码后的键名检查重复。拒绝未知字段、布尔数值和非有限值。
所有数值字段均拒绝科学计数法，包括 `0e0`、`1E+0` 和含指数的数字字符串。
键名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），解码转义后也会校验。
字符串外允许 JSON 标准空白（空格、制表符、回车、换行）。
数值可用普通 JSON 数字（最多 40 字符）或十进制字符串（整数部分 1 至 19 位，可带负号），最多 12 位小数。负零归零。
计数 `days`、`good`、`total` 用 JSON 数字时必须写成整数，`30.0` 和 `100000.0` 均无效。
为兼容已有输入，计数字符串允许全零小数部分，如 `"30.0"` 与 `30` 视为同一天数，输出均为 `"30"`，同批出现判为重复窗口。
所有 pct 字段均按百分数输入，99.9 表示 99.9%。

|字段|约束|
|---|---|
|target_pct|必填，(0,100]|
|incident_error_pct|可选，[0,100]，默认 100，仅用于故障模拟|
|windows|必填，1 至 5 项，按 days 严格递增，每项为独立窗口快照|
|windows[].days|必填整数，7、28、30、90、365 中任选，不重复|
|windows[].good、total|必填整数，0 ≤ good ≤ total ≤ 10^18 且 total > 0|
|dependencies|可省略。提供时必须有 mode 和 members|
|dependencies.mode|serial 串联或 parallel 并联|
|dependencies.members|1 至 32 个对象，每项必填 id 和 slo_pct|
|id、slo_pct|区分大小写的唯一 ID，ASCII 字母开头，后接最多 47 个字母、数字、下划线或短横线。依赖目标 [0,100]|

## 计算与边界

记 D 为窗口天数，W = D × 86400 秒，E = 100 − target_pct，B = total × E / 100。
失败数 F = total − good。等效停机秒数 W × E / 100，分钟数为秒数除以 60。
事件口径仅在流量均匀且停机时请求全部失败的假设下可换算为停机时间。

|判定|结果|
|---|---|
|目标 > 组合可用性|CRITICAL / DEPENDENCY_LIMIT，等于或低于时通过|
|B − F ≤ 0|CRITICAL / FREEZE_RELEASE，冻结发布，耗尽天数 0|
|B − F > 0|不冻结。F > 0 时剩余天数为 D × (B − F) / F，F = 0 时为 null|
|错误率阈值 ≥ 100%|WARNING / UNREACHABLE_RULE，每窗口最多一次|
|模拟错误率 ≤ 阈值|检测与复位均为 null，严格超过才触发|

剩余百分比为 100 × (B − F) / B，保留超支负值。目标 100% 时 B 为零，比例为 null，按零额度冻结。
预测按当前平均每日失败数与固定额度外推，不计滚动补回、流量变化或未来请求增长。
各依赖概率 p = slo_pct / 100。串联为各 p 之积，并联为 1 减各 (1 − p) 之积。组合概率乘以 100 得到 availability_pct。
假定独立失效、串联全部必需、并联任一可用即可。给定目标仅作规划上限，无法证明真实可用性。

|name|action|预算消耗 P (%)|长窗 L|短窗 S|
|---|---|---|---|---|
|fast|Page|2|1 小时|5 分钟|
|medium|Page|5|6 小时|30 分钟|
|slow|Ticket|10|3 天|6 小时|

窗口统一换秒。燃烧倍数 R = W × P / (100 × L)，错误率阈值 T = E × R（%）。
长短窗平均错误率均 > T 才触发，任一回落至 ≤ T 即解除。假设恒定流量，初始零错误，
错误率跃升至 I = incident_error_pct 并保持至少 L 秒后归零。I > T 时，
检测边界为 L × T / I 秒，恢复后复位时间为 S × (1 − T / I) 秒。
严格大于时在检测边界之后触发。未计采样间隔、评估延迟或持续条件。无实时监控接入。

## JSON 输出

所有数值为普通十进制字符串，去掉小数末尾的零，零为 "0"。演示数据生成、计算和报告舍入均使用独立的 512 位有效数字 Decimal 上下文。
remaining_pct、days_to_exhaustion、burn_rate、error_rate_pct、detection_seconds、reset_seconds 这六个商最多保留 48 位小数，
按 ROUND_HALF_UP 舍入。故障是否触发通过交叉相乘判定，时间计算不使用已舍入的倍数。

- 顶层 title、policy、disclaimer、timing_model 为说明文本，target_pct、incident_error_pct 为生效参数。
- dependencies 为 null 或含 mode、members（id、slo_pct）、availability_pct（组合百分数）的对象。
- windows 数组每项含 days、good、total、bad、allowed_bad（精确额度）、max_bad（向下取整）、downtime_minutes、downtime_seconds、
  remaining_bad、remaining_pct、freeze_release（布尔）、days_to_exhaustion 和 rules。可空数值见边界表。
- rules 数组每项含 name、action、budget_pct、long_seconds、short_seconds、burn_rate、error_rate_pct、detection_seconds、reset_seconds。
- alerts 数组每项含 level、code、days（依赖告警为 null）和 message。无告警为空数组。

## Markdown 输出

报告列出目标、风险提示、可选的依赖组合及成员、滚动预算和多窗口燃烧率。表格中 — 表示 null，冻结发布用是或否表示。
仅上述六个商按 ROUND_HALF_UP 展示至多 8 位小数。舍入改变数值时加 ≈，若非零值会舍入成零，则保留 JSON 原值且不加 ≈。

组合可用性与 JSON 完全一致，保留全部有效数字，最多 446 位小数。以 12 个目标均为 99.99% 的并联依赖为例，
组合可用性的小数点后有 46 个 9，低于 100%，目标为 100% 时触发 DEPENDENCY_LIMIT。
成员逐行列出。可用性数字文本超过 64 个字符时，报告用带 `overflow-wrap:anywhere` 样式的 HTML 块允许换行。
若阅读器过滤内联样式，长数字仍可能占用较宽的行。

## 资源索引

- `engine.py` 离线命令行与内置脱敏演示
- `test_engine.py` 规则、文档示例及 CLI 回归测试
- `SKILL.md` 输入输出与边界说明
