---
name: chaos-blast-steady-guard
display_name: "混沌工程演练爆炸半径、稳态假设（Steady-State）熔断护栏与演练窗口合规校验器"
version: "1.0.0"
description: "Check chaos plans for capacity, guardrails, dependency conflicts and protected windows before injection."
description_zh: "在注入前校验演练范围、稳态、自动熔断、回滚、月度错误预算及保护窗口。"
---
# 混沌演练预检

适用于 SRE 评审故障注入申请或批量排期。仅供辅助检查，不执行注入，不构成最终审计或上线批准。
所有默认值、可配置阈值和样例参数均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在本技能目录运行，需 Python 3.10+。将下方 JSON 保存为 `plan.json`。

```bash
python -X utf8 engine.py --input plan.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0。加 `--strict-exit` 时任一 CRITICAL 退出 2，正常或仅 WARNING 退出 0。
参数或输入无效写 stderr 并退出 1。演示含正常与阻断案例，严格模式退出 2。

```json
{
  "policy": {"max_pod_pct": 25, "max_az": 1, "budget_floor_pct": 25, "max_duration_s": 1800},
  "windows": [{"kind": "freeze", "start": "2030-06-01T01:10:00Z", "end": "2030-06-01T02:00:00Z"}],
  "experiments": [{
    "id": "probe-a", "environment": "prod", "unit": "pod",
    "healthy": 4, "targets": 1, "per_unit_rps": 400, "peak_rps": 900,
    "dependencies": ["cache-a"], "budget_pct": 60,
    "start": "2030-06-01T01:00:00Z", "end": "2030-06-01T01:10:00Z",
    "steady": {"error_pct": "0.1", "p99_ms": 150, "throughput_rps": 800},
    "auto_abort": {"error_pct": 1, "p99_ms": 300, "throughput_rps": 700},
    "duration_cap_s": 900, "rollback": {"verified": true, "seconds": 45}, "rto_s": 60
  }]
}
```

示例返回 `blocked=false`，剩余容量 1200 RPS，时长 600 秒，告警为空。

## 输入约定

UTF-8 JSON 对象，拒绝重复键、多余字段、控制字符和空值 null。数字或数字字符串仅用普通十进制，
整数部分 1–30 位，小数部分可选 1–12 位。拒绝指数、布尔数值、负数和非有限值，负零归零。
所有 `_pct` 均为 0–100 的百分数。时间严格为 UTC `YYYY-MM-DDTHH:MM:SSZ`，开始早于结束。

- `policy` 可省略或部分覆盖，示例展示全部默认值。`max_az` 为非负整数，`max_duration_s` 为正秒数。
- `windows` 必填数组，可空。每项必填 `kind`（freeze 或 peak）、`start`、`end`。
- `experiments` 必填非空数组。每项必填下列基础字段。
  - `id` 全局唯一，`dependencies` 为非空、无重复依赖 ID 数组。ID 区分大小写，匹配 `[A-Za-z0-9][A-Za-z0-9_.-]{0,63}`。
  - `environment` 为 prod 或 test，`unit` 为 pod 或 az。`healthy` 为当前健康单元数，`targets` 为其中拟失效数，均为正整数且后者不超过前者。
  - `per_unit_rps` 为每单元可持续容量，`peak_rps` 为实时峰值，均须为正。`budget_pct` 为月度剩余错误预算比例。`start`、`end` 为计划注入区间。
- 以下护栏及其子字段缺失会产生 CRITICAL，提供时必须符合类型与范围。
  - `steady` 和 `auto_abort` 均为对象，含错误率 `error_pct`、正延迟 `p99_ms` 和正吞吐量 `throughput_rps`。后者声明已启用的自动触发条件。
  - `duration_cap_s` 为自动停止时限，`rto_s` 为恢复时间目标，均为正秒数。`rollback` 含布尔值 `verified` 与非负耗时 `seconds`。

## 判定边界

|项目|规则与告警码|
|---|---|
|爆炸半径|Pod 目标占比超过 max_pod_pct 或 AZ 目标数超过 max_az 触发 BLAST_RADIUS。按原值交叉相乘判定|
|容量|（healthy − targets）× per_unit_rps 小于峰值触发 OUTAGE_RISK，等于峰值仅 WARNING NO_HEADROOM|
|并发|区间左闭右开，端点相接不重叠。跨环境也按完整依赖 ID 比对，重叠且有交集时双方 SHARED_DEPENDENCY|
|稳态与熔断|缺项触发 STEADY_MISSING 或 AUTO_ABORT_MISSING。错误率和延迟超过上界、吞吐低于下界即越界。自动上界低于稳态上界或自动下界高于稳态下界触发 TRIGGER_CONFLICT|
|时长|缺失 CAP_MISSING，未满足计划秒数 ≤ duration_cap_s ≤ max_duration_s 触发 DURATION|
|回滚|未验证或缺项 ROLLBACK_MISSING，耗时 > rto_s 触发 ROLLBACK_SLOW|
|仅生产|预算 ≤ budget_floor_pct 触发 ERROR_BUDGET，与任一保护区间重叠触发 PROTECTED_WINDOW|

## 输出与限制

JSON 顶层含 `policy_tag`、`disclaimer`、合并后的 `policy`、布尔值 `blocked` 和输入顺序的 `experiments`。
每项含 `id, environment, unit, targets, healthy, blast_pct, remaining_rps, peak_rps, duration_s, budget_pct, alerts`。
数值均为去尾零十进制字符串，`blast_pct` 展示值按 ROUND_HALF_UP 保留至多两位小数。
`alerts` 为对象数组，含 `level, code, message`。除 NO_HEADROOM 外均为 CRITICAL，任一即阻断。
Markdown 按演练列出指标与风险。仅基于申报数据，假设单元同容量、目标全部失效。请纳入所有相关演练、共享资源与保护窗口。
工具无法核实监控接线、回滚证据、流量分布或预算实时性。

## 资源索引

- `engine.py` 提供 CLI、内置演示与报告。
- `test_engine.py` 提供边界、输入及 CLI 回归测试。
- `SKILL.md` 提供字段和规则说明。
