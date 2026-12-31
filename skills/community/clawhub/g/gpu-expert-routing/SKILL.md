---
name: gpu-expert-routing
display_name: "稀疏专家路由溢出核算"
version: "1.0.0"
description: "Compute expert capacity, dropped gate mass and tokens without surviving routes."
description_zh: "按权重和令牌编号复核稀疏专家路由，定位溢出与完全失路的令牌。"
---
# 稀疏专家路由溢出核算

适用于离线复核单批次候选路由、调整容量系数前后对比。仅作辅助核算，不构成最终审计结论。
容量系数与告警分级均为**拟议 / PENDING_POLICY_PARAM**。不测量 GPU 性能，不重路由或重新归一化。

## 使用示例

在仓库根目录使用 Python 3.10+，将下列 JSON 保存为 `batch.json`。

```json
{
  "expert_count": 2,
  "capacity_factor": "0.5",
  "tokens": [
    {"token_id": "A", "routes": [{"expert_id": 0, "weight": 1}]},
    {"token_id": "B", "routes": [{"expert_id": 0, "weight": "0.25"}, {"expert_id": 1, "weight": "0.75"}]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input batch.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例的 3 条路由分得每位专家 1 个槽位。专家 0 保留 A，专家 1 保留 B，丢弃权重为 0.250000，状态 WARNING。
内置演示中 T04 完全失路，严格模式返回 2。

`--demo` 和 `--input PATH` 必选其一。`--format` 可选 json 或 md，默认 md。
有效输入默认返回 0。指定 `--strict-exit` 后仅 CRITICAL 返回 2。参数、文件或数据无效返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

## 输入约束

UTF-8 JSON 对象，可带 BOM。下表各层字段全部必填，不接受额外字段或重复键。

|层级|字段|要求|
|---|---|---|
|根|expert_count|正整数，含空闲专家|
|根|capacity_factor|正数|
|根|tokens|非空令牌对象数组|
|令牌|token_id|唯一非空字符串，无首尾空白、C0、DEL、C1、Zl、Zp 或孤立代理码点|
|令牌|routes|非空路由对象数组|
|路由|expert_id|整数，0 ≤ 索引 < expert_count，同令牌内不得重复|
|路由|weight|闭区间 [0,1]，每个令牌的权重和须精确等于 1|

数值可用 JSON 数字或同形字符串，使用 ASCII 十进制，整数与小数部分各最多 36 位。
禁止布尔值、非有限值、指数、加号、冗余前导零及空白。负零按零处理，整数允许全零小数部分。

## 规则与边界

每位专家槽位 = 向上取整（全部候选路由条数 × 容量系数 ÷ 专家数）。
各专家独立按原始权重降序、同权按 token_id 区分大小写的 Unicode 码点升序排列。
零权路由也占槽，保留即算存活。每条被丢弃路由的原始权重只加一次，合计后用 ROUND_HALF_UP 保留六位小数。

|条件|处理|
|---|---|
|权重和 < 1 或 > 1|拒绝输入|
|权重和 = 1|参与排序|
|从 1 起的名次 < 或 = 槽位|保留|
|名次 > 槽位|丢弃|
|没有丢弃|OK|
|有丢弃，所有令牌仍有路由|WARNING|
|至少一个令牌无存活路由|CRITICAL|

## Markdown 输出

默认报告列出分级、容量与丢弃统计、完全失路的令牌，以及各专家的保留与丢弃名单。
三类名单的顺序与 JSON 输出一致。每个 ID 先写成带双引号的 JSON 字符串，再转义 Markdown 特殊字符。
引号外的顿号分隔不同 ID，例如 `"B"、"C、D"` 与 `"B、C"、"D"` 表示两组不同的令牌。
空名单显示为 `无`，单个 ID 为“无”时显示为 `"无"`。

## JSON 输出

|字段|类型与含义|
|---|---|
|skill_id|字符串，固定为 499_gpu_expert_routing|
|policy, disclaimer|字符串，拟议标记与辅助核算声明|
|status|字符串，按上表分级|
|expert_count, assignments, slots_per_expert, dropped_routes|整数，专家数、候选路由总数、每专家槽位、丢弃条数|
|capacity_factor|字符串，精确十进制系数，去除无意义小数零|
|dropped_gate_mass|字符串，丢弃权重合计，可超过 1|
|unrouted_tokens|完全失路的令牌 ID 字符串数组，按码点升序|
|experts|仅含收到候选路由的专家对象，按索引升序|
|experts[].expert_id|整数索引|
|experts[].kept_tokens, experts[].dropped_tokens|按竞争顺序列出的保留、丢弃令牌 ID 字符串数组|

## 资源索引

- `engine.py` 提供校验、核算、脱敏演示与中文 Markdown 报告。
- `test_engine.py` 在当前进程内运行单元测试与命令行回归测试，使用内存模拟输入文件，不创建临时文件或目录。
