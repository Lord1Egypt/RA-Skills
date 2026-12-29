---
name: support-erlangc-staff-calc
display_name: "客服/运维工单队列 Erlang-C 排班坐席核算、平均应答速度（ASA）与放弃率仿真器"
version: "1.0.0"
description: "Size active and scheduled agents per interval using Erlang-C, service targets and occupancy limits."
description_zh: "按时段估算等待概率、平均应答时间、服务水平、放弃风险及损耗后的排班需求。"
---
# 客服与运维队列排班核算

适用于客服中心、网络运维中心和 IT 服务台的单队列容量规划。
仅作排班辅助工具，不构成最终审计或履约结论。所有目标、损耗、耐心及风险阈值均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在本目录使用 Python 3.10+，仅需标准库。

~~~bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
~~~

必选且互斥的来源为 `--demo` 或 `--input <path.json>`（路径为 `-` 时读取标准输入）。
`--format json|md` 默认 md，`-h/--help` 显示帮助。输入或参数错误返回 1。
有效报告默认返回 0，指定 `--strict-exit` 后含 CRITICAL 返回 2（包括演示），仅 WARNING 或无告警返回 0。

将下列 UTF-8 JSON 保存为 sample.json。此例每半小时预计 72 个请求，每秒 0.04 个。

~~~json
{
  "policy": {
    "target_pct": 80, "target_sec": 20, "max_occupancy_pct": 85,
    "shrinkage_pct": 20, "patience_sec": 60
  },
  "intervals": [
    {"id": "slot_A", "start_min": 480, "end_min": 510,
     "lambda": "0.04", "aht_sec": 200, "agents": 12}
  ]
}
~~~

示例负荷为 8 Erlang，最低在岗 11 人，当前富余 1 人，折算 13.75 FTE，需排班 14 人。

## 输入约定

根对象仅含必填 intervals 和可选 policy。禁止重复键、未知字段、布尔数和非有限数。
字段名和字符串值解码后均不得含 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F）。
小数可用 JSON 数值或普通十进制字符串（整数部分 1 至 9 位），最多 9 位小数。两种形式均禁止指数记法。负零按零处理。
整数栏只接受 JSON 整数。使用匿名编号。

|intervals 数组内必填字段|含义及范围|
|---|---|
|id|区分大小写且唯一，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`|
|start_min, end_min|当日整数分钟，0 ≤ 起点 < 终点 ≤ 1440，左闭右开|
|lambda|每秒到达率，0 至 10000，按预计到达量除以时段秒数换算|
|aht_sec|平均处理秒数，(0,86400]|
|agents|当前实际在岗整数，0 至 20000，已扣除损耗|

每天输入 1 至 96 段，按时间排列，允许相接或留空，不许重叠。负荷不得超过 10000 Erlang，按占用上限推算的在岗需求不得超过 20000 人。

|policy 可选字段（拟议 / PENDING_POLICY_PARAM）|默认|范围|
|---|---:|---|
|target_pct|80|(0,100)|
|target_sec|20|(0,86400]|
|max_occupancy_pct|85|(0,100]|
|shrinkage_pct|20|[0,100)，休息、培训及缺勤合计|
|patience_sec|60|(0,86400]，统一耐心秒数|

## 计算与边界

设 A = lambda × aht_sec。由 B₀ = 1 递推 Bₙ = A Bₙ₋₁ / (n + A Bₙ₋₁)，避免阶乘。
在 n > A 时，等待概率 C = n Bₙ / (n − A + A Bₙ)，ASA = C × aht_sec / (n − A)。
在稳态下，单坐席直接取 C = A，双坐席直接取 C = A² / (2 + A)，避免递推中的舍入误差影响中点进位。
例如双坐席且 A = 0.097152 时，C = 576081 / 128000000 = 0.0045006328125，JSON 和 Markdown 均显示 `0.004500632813`。
等待超过 t 秒的概率为 C × exp(−(n − A)t / aht_sec)。服务水平为目标秒数对应尾概率的补数。
按人数递增寻找首个稳定、服务水平 ≥ 目标且占用率 ≤ 上限的 n。排班 FTE = n / (1 − 损耗百分数 / 100)，人数向上取整。
使用 Decimal 60 位精度与 Decimal.exp()，判定在展示舍入前完成。

|条件|处理|
|---|---|
|A = 0|约定最低在岗、等待、占用及放弃为零，服务水平 100%，允许零坐席|
|A > 0 且 agents ≤ A|CRITICAL UNSTABLE，当前等待概率、ASA、服务水平和放弃估算为 null|
|当前需求占用率 > 90%|CRITICAL BURNOUT，等于 90% 不触发|
|最小方案占用率 > 90%|CRITICAL PLAN_BURNOUT，提示收紧自定上限|
|当前需求占用率 > 设定上限|WARNING OVER_CAP，等于上限通过|
|当前服务水平 < 目标|WARNING LOW_SL，等于目标通过|

告警可并存。正负荷且无人时占用率为 null，跳过占用判断。过载时需求占用率可超过 100%。

## JSON 输出

根对象含 policy_status（拟议标记）、disclaimer（辅助说明）、policy（五项生效参数及固定 burnout_pct 为 90）、intervals 和 alerts。
alerts 为对象数组，每项含 id、level、code、message 四个字符串。无告警时为空数组。
时段分钟、人数和差额为整数。其余数值为普通十进制字符串，负荷保留乘积精度，其余最多 12 位小数，ROUND_HALF_UP，省略尾零。极小概率可显示为零。Markdown 使用相同的数值格式，以 — 表示 null。

|intervals 每项字段|含义|
|---|---|
|id, start_min, end_min, lambda_per_sec, aht_sec, agents|编号、起止分钟、每秒到达率、处理秒数、当前在岗|
|erlangs, occupancy_pct|负荷、当前需求占用百分数|
|p_wait, asa_sec|当前等待概率（0 到 1）、平均应答秒数|
|service_level_pct, abandonment_proxy_pct|当前目标时间内应答百分数、等待超过耐心时限的百分数|
|required_active, required_sl_pct, required_occupancy_pct|最低在岗人数及相应服务水平、占用百分数|
|scheduled_fte, scheduled_agents, active_gap|排班折算量、排班整数人数、当前在岗减最低在岗（负数为缺口）|

## 限制

各段独立稳态，假设泊松到达、指数服务时间、同质坐席、先到先服务、无限等候空间。
Erlang-C 假设无人放弃。放弃估算仅用于统一耐心情景，未回算离队影响，不能代表实测放弃率。
不模拟跨段积压、多技能路由、轮班合法性或合同扣款。

## 资源索引

- `engine.py` 提供 CLI、演示和报表。
- `test_engine.py` 覆盖公式、边界、文档示例与退出码。
