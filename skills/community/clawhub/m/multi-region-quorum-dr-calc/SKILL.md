---
name: multi-region-quorum-dr-calc
display_name: "多活/两地三中心容灾架构脑裂仲裁（Quorum）、跨区流量成本与单区故障承压核算器"
version: "1.0.0"
description: "Audit majority placement, single-domain failover capacity and annual egress costs."
description_zh: "复核多活或两地三中心的投票分布、峰值接管余量及多活与主备出站费用差额。"
---
# 容灾架构核算

适用于 Raft、Paxos、etcd、数据库等采用固定等权多数派的单个投票组，或无状态网关。
仅作架构核算辅助工具，不构成最终审计结论。输入参数和策略阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录执行，示例文件由调用方提供。也可用 `--input -` 从标准输入读取下方 JSON。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 和 `--input` 必选其一。可选 `--format json|md`，默认 md。
`-h` 或 `--help` 查看帮助。有效输入默认退出 0，启用 `--strict-exit` 后任一 CRITICAL 返回 2，
无告警或仅 WARNING 返回 0。参数或输入错误返回 1，错误写入标准错误流。内置演示含两级告警。

```json
{
  "mode": "consensus",
  "peak_qps": 8000,
  "surge_pct": 20,
  "cap_pct": 80,
  "zones": [
    {"az":"A1","region":"R1","voters":1,"capacity_qps":12000},
    {"az":"B1","region":"R2","voters":1,"capacity_qps":12000},
    {"az":"C1","region":"R3","voters":0,"witnesses":1,"capacity_qps":0}
  ],
  "traffic": {
    "az_rate":"0.02","region_rate":"0.35",
    "active_active":{"replication_gb":30000,"api_gb":8000},
    "active_passive":{"replication_gb":20000,"api_gb":500}
  }
}
```

示例共 3 票，多数派 2 票，接管需求 9600 QPS，最小余量 0，退出 0。
多活和主备年费分别为 40800.00、6900.00 元，年差额 33900.00 元。

## 输入 JSON

UTF-8，可含 BOM。各对象不允许重复键、额外字段或缺失必填字段。
键名和字符串值均禁止 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括转义后得到的控制字符。
JSON 数字和数字字符串均禁止科学计数法（含 `e` 或 `E`），只接受普通十进制写法。
整数部分为 1 至 16 位 ASCII 数字，小数点后如有小数须为 1 至 8 位，末尾的零也计入位数。
数值须有限且在 0 至 10^15 之间，可带负号表示负零，布尔值无效。仅使用脱敏标识。

|字段|要求|
|---|---|
|mode|consensus 需至少一张普通票，stateless 要求全部票数为零|
|peak_qps|正数，全局业务峰值|
|surge_pct、cap_pct|可选切换增幅百分数和利用率上限百分数，分别默认 0、80，上限范围 (0,100]|
|zones|1 至 1000 个对象，全局容量为正|
|zones[].az、region|全局唯一可用区和所属地域，区分大小写，ASCII 字母开头，后接字母、数字、下划线或连字符，总长 1 至 32|
|zones[].voters、witnesses|普通票数和另计的见证票数，均须为整数。允许小数部分全为零的写法（如 `2.00`、`"1.000"`），非零小数直接拒绝。仅 witnesses 可省略，默认 0|
|zones[].capacity_qps|可承接业务的原始容量，见证本身不提供容量。容量和两种票数不可同时为零|
|traffic.az_rate、region_rate|同地域跨可用区复制、跨地域 API 的统一出站单价，元/GB|
|traffic.active_active、traffic.active_passive|两方案各含 replication_gb、api_gb，分别为上述两类每月计费 GB，去重后填报|

## 判定与边界

|项目|规则|
|---|---|
|仲裁|总票 N 含见证，固定门槛 floor(N/2)+1。逐一移除一个可用区，再分别移除一个完整地域，每次从全健康开始|
|余票|小于门槛报 CRITICAL QUORUM_LOST，等于或大于通过。无状态跳过仲裁|
|偶数票|正偶数报 WARNING EVEN_VOTES，奇数不报|
|独立见证|普通票恰跨两个地域且两者之外无见证票报 WARNING NO_INDEPENDENT_WITNESS。同地域其他区不能替代第三地域|
|容量|需求为峰值 × (1 + 增幅/100)，可用量为健康容量 × 上限/100。可用量减需求小于零报 CRITICAL OVERLOAD，等于零恰好满足，大于零有余量|
|费用|分项月费为流量乘单价，精确加总后乘 12，两方案年费分别按 ROUND_HALF_UP 保留两位后再相减。差额为多活年费减主备年费，负数代表多活更低|

## 输出 JSON

所有数值为定点十进制字符串。JSON 和 Markdown 中的普通票、见证票、总票、门槛及余票均以整数显示。
保留两位的小数舍入为零时显示为 `0.00`。除下列可空项以外各字段均有值。

- 顶层 policy、disclaimer、mode、peak_qps、surge_pct、cap_pct、demand_qps、total_votes、quorum
  分别为参数标签、声明、模式、峰值、增幅、上限、接管需求、总票、门槛（无状态为 null）。
- zones 数组回显 az、region、voters、witnesses、capacity_qps，含补齐的默认值。
- outages 数组每项含 scope（az 或 region）、id、remaining_votes、quorum_ok（布尔，无状态为 null）、
  healthy_qps、usable_qps、utilization_pct、margin_qps。利用率为需求除以健康容量的百分数，
  ROUND_HALF_UP 保留两位，零容量为 null。判定使用未舍入余量。
- costs 含 az_rate、region_rate、active_active、active_passive、annual_delta。
  每方案含 replication_gb、api_gb、az_monthly、region_monthly、monthly、annual。
- alerts 为含 level、code、message 的对象数组，无告警为空数组。

## 限制

按申报地域识别独立性，须另行确认协议支持见证投票、真实故障隔离及数据副本可用性。
多数派丢失表示无法维持仲裁，不能据此断定已发生脑裂。容量按完全可调度相加，
未模拟网络分区、切换时间和链路瓶颈。两方案仅比较恒定月流量出站费，不含折扣、计算和存储费用。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行和内置演示。
- `test_engine.py` 提供规则、输入、文档示例及命令行回归测试。
