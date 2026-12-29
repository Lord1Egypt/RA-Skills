---
name: lb-healthcheck-drain-audit
display_name: "负载均衡健康检查、会话保持（Sticky Session）与优雅停机（Connection Draining）零中断审计器"
version: "1.0.0"
description: "Audit rollout timing, probe isolation, N-1 capacity and sticky session drain risk offline."
description_zh: "发布前核对摘流时序、探针职责、故障切换、滚动批次与本地粘性会话风险。"
---
# 使用示例

在本目录使用 Python 3.10+。将下方完整示例保存为 input.json 后可运行第二条命令。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一，路径为 `-` 时读取标准输入。可选 `--format json|md` 默认 json，
`--strict-exit` 使 CRITICAL 返回 2。其他有效报告返回 0，输入错误返回 1 并写入标准错误。
`-h` 或 `--help` 显示帮助。示例文件结果为 PASS，演示含 PASS、WARN、CRITICAL 检查项。

```json
{
  "services": [
    {
      "id": "svc-a",
      "preStop_delay": 5,
      "lb_deregistration_propagation_sec": 5,
      "app_graceful_shutdown": 12,
      "max_inflight_request_p99": 10,
      "termination_grace_period": 30,
      "lb_drain_timeout": 20,
      "shutdown_buffer": 5,
      "interval": 3,
      "unhealthy_threshold": 3,
      "failover_sla_sec": 10,
      "replicas": 5,
      "maxUnavailable": 1,
      "min_serving_replicas": 3,
      "readiness_enabled": true,
      "liveness_enabled": true,
      "readiness_external_db": true,
      "liveness_external_db": false,
      "stateful": true,
      "sticky_cookie": true,
      "session_externalized": true
    }
  ]
}
```

## 输入约束

UTF-8 JSON（可带 BOM），根对象仅含 services 数组，1 至 1000 项。示例字段全部必填，
拒绝重复键、多余字段及重复 id。id 区分大小写，限 `svc-[a-z]{1,16}`。
数值可用 JSON 数字或十进制字符串，整数部分最多 9 位，小数最多 6 位，非负，
禁止指数、前导加号、多余前导零、空白和布尔数值，负零归零。采用 Decimal 和 ROUND_HALF_UP，比较前不舍入。

- 示例中 preStop_delay 至 interval 及 failover_sla_sec 均为秒，后两者必须大于零。排空为零表示未启用。
- unhealthy_threshold 为连续判死次数。它与 replicas、min_serving_replicas 均为正整数。
  maxUnavailable 为非负整数副本数。最低服务数与不可用数各自不得超过 replicas。
- 最后七项均为 JSON 布尔值。两个 enabled 表示探针启用，external_db 表示相应探针依赖外部数据库，
  禁用探针不能声明依赖。就绪探针单独依赖数据库不触发重启告警。
  stateful、sticky_cookie、session_externalized 分别表示有状态、Cookie 固定节点、会话已外置。

## 判定边界

全部阈值及风险分级均为拟议 / PENDING_POLICY_PARAM。满足下表条件触发对应级别，否则 PASS。
本地粘性指 stateful 和 sticky_cookie 均为真且 session_externalized 为假。

|code|触发条件|level|
|---|---|---|
|PROPAGATION|preStop_delay < lb_deregistration_propagation_sec|CRITICAL|
|INFLIGHT|app_graceful_shutdown < max_inflight_request_p99|CRITICAL|
|TERMINATION|termination_grace_period < preStop_delay + lb_drain_timeout + shutdown_buffer|CRITICAL|
|READINESS|readiness_enabled 为假|WARN|
|LIVENESS|liveness_enabled 为假|WARN|
|DB_RESTART|liveness_external_db 为真|CRITICAL|
|FAILOVER|unhealthy_threshold × interval > failover_sla_sec|CRITICAL|
|HEADROOM|replicas − maxUnavailable − 1 < min_serving_replicas|CRITICAL|
|LOCAL_SESSION|本地粘性|WARN|
|DRAIN_SPILL|本地粘性且 lb_drain_timeout 为零或本地粘性且排空短于在途 P99|CRITICAL|

## 输出与局限

JSON 根字段为 title（标题）、policy（拟议标记）、disclaimer（声明）、status（全局最高级别，
CRITICAL 优先于 WARN，最后为 PASS）及 services（输入顺序）。各服务含 id、parameters
（除 id 外的全部输入字段，数值转为普通十进制字符串，布尔值保持原类型）和 checks 数组。
每项含 code、level、message（中文核查内容）、actual、op、target。
数值检查以字符串给出左值和右值，op 为 `>=` 或 `<=`，表示通过条件。
风险检查 actual 为是否触发，op 为 `==`，target 为 false。Markdown 按服务列出检查表。

仅为配置审计辅助工具，不构成最终审计结论或零中断保证。
判死估算未计入探针超时与网络抖动。容量按额外损失一个副本计算，不计临时扩容，负余量代表缺口。
排空无法保证本地会话迁移，P99 也不覆盖全部长连接。工具不访问线上环境，不解析代理配置。

## 资源索引

- `engine.py` 提供离线 CLI 与脱敏演示。
- `test_engine.py` 提供边界、示例与命令行回归测试。
