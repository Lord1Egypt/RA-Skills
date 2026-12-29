---
name: llm-finetune-rag-tco-calc
display_name: "企业大模型微调（LoRA/全参）vs RAG vs Prompt 工程 12 个月全周期 TCO 盈亏平衡器"
version: "1.0.0"
description: "Compare 12 and 24 month costs, retraining schedules and capacity-constrained break-even volumes."
description_zh: "对比托管提示工程、企业检索增强和自建微调，计算月请求盈亏平衡点与峰值容量。"
---
# 使用示例

适用于架构选型、专用 GPU 闲置复核和知识更新预算。本工具仅辅助预算测算，不构成最终审计或采购结论。
所有输入假设与风险阈值均为拟议 / PENDING_POLICY_PARAM。

在本目录使用 Python 3.10+，仅依赖标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <路径>`（`-` 读取标准输入）。
`--format json|md` 默认 json。`--strict-exit` 使任意 CRITICAL 返回 2，否则有效输入返回 0。
输入或参数错误返回 1，错误写入标准错误流。演示含闲置和正常模型，严格模式返回 2。

将以下脱敏假设保存为 UTF-8 的 case.json。严格模式返回 0，12 个月 A 合计 360000.00 元。

```json
{
  "monthly_requests": 500000,
  "tokens_per_request": 2000,
  "peak_ratio": 2,
  "api_per_million": 30,
  "rag_extra_tokens": 800,
  "embedding_per_million": "0.5",
  "vector_monthly": 1800,
  "refresh_monthly": 1200,
  "models": [
    {
      "id": "adapter",
      "mode": "lora",
      "cadence": "quarterly",
      "curation": 30000,
      "initial_gpu_hours": 120,
      "retrain_gpu_hours": 30,
      "training_hour_price": 20,
      "gpu_count": 2,
      "inference_hour_price": 10,
      "tokens_per_gpu_hour": 2000000
    }
  ]
}
```

## 输入字段

示例中全部字段必填，禁止多余字段、重复键及重复模型 id。models 为非空数组。
数值接受有限 JSON 数字或普通十进制字符串（整数部分 1 至 15 位），非负且小于 10 的 15 次方，
最多 8 位小数，拒绝布尔值。金额用元。以下标明正数的字段不得为零。

|根字段|含义|
|---|---|
|monthly_requests|月请求数，整数|
|tokens_per_request|A、C 每请求基础 Token，正整数|
|peak_ratio|峰值与平均吞吐之比，至少 1|
|api_per_million|A、B 每百万 Token 混合单价|
|rag_extra_tokens|B 每请求附加上下文 Token，整数|
|embedding_per_million|B 按基础 Token 估算的每百万嵌入单价|
|vector_monthly、refresh_monthly|B 向量库月租、摄取刷新月费（含文档嵌入）|

|models 元素字段|含义|
|---|---|
|id|唯一标识，匹配 `[a-z][a-z_-]{0,31}`|
|mode、cadence|微调类型 lora 或 full，基准重训频率 weekly 或 quarterly|
|curation|一次性数据整理费|
|initial_gpu_hours、retrain_gpu_hours|首训及每次重训的总 GPU 小时，正数|
|training_hour_price|训练每 GPU 小时单价|
|gpu_count、tokens_per_gpu_hour|推理 GPU 数和单卡每小时有效 Token，两者均为正整数|
|inference_hour_price|推理每 GPU 小时单价|

## 成本与边界

按恒定月用量和单价分别计算 12、24 个月。A 按基础 Token 计费。
B 按基础加附加 Token 计 API 费，另加嵌入、向量库、刷新。
C 为整理费加首次训练费、重训费及全天候推理租金。推理按每月 730 小时折算，
训练另购。首次训练之外，每年按周计 52 次或按季度计 4 次，含期末更新。
两种模式分别按用户提供的工时和吞吐测算。两种频率同时输出，cadence 标记基准。

平均负载为月基础 Token 除以集群月吞吐上限（卡数 × 730 × 单卡小时吞吐）。
峰值需求为月基础 Token 乘峰均比。按原值独立判断，两种风险可同时出现。

|拟议 / PENDING_POLICY_PARAM|小于|等于|大于|
|---|---|---|---|
|平均负载对 30%|CRITICAL LOW_LOAD|正常|正常|
|峰值需求对集群上限|正常|正常|CRITICAL PEAK_OVERLOAD|

令 G 为 C 总成本减托管周期固定费，S 为月请求量增加 1 时托管周期成本增量。
S 为正且 G 非负时，等成本月请求数为 G/S，首次严格节省为向下取整再加 1。
G 为负时从零请求即节省。S 为零且 G 非负时无严格节省，G 同为零则始终相等。
超过峰值容量时需重新配置并复算，不自动扩容。未评估质量、知识时效达标情况、税费或折现。

## JSON 输出

数值均为定点字符串。Decimal 按 ROUND_HALF_UP 将金额独立显示到分、负载百分数到六位小数，
分项显示和可能与合计有尾差。比较与求解使用舍入前成本。

- 根对象含 title、policy、disclaimer、low_load_pct、monthly_requests、monthly_tokens（基础量）、periods 数组。
- 每期含 months、A（api、total）、B（api、embedding、vector、refresh、total）、models 数组。
- 每个模型含 id、mode、cadence、load_pct、max_requests（峰值约束下最大月请求整数）、
  critical（风险代码数组）、sensitivity（weekly、quarterly 两项）。
- 每项含 runs（重训次数）、C（curation、initial_training、retraining、inference、total）、
  cheaper_than（按当前用量严格比 C 贵的托管方案代号数组，仅比较成本）、vs_A、vs_B。
- 两个 vs 对象均含 equal_requests（唯一非负等成本点的精确分数对象 numerator、denominator，否则 null）、
  always_equal（布尔）、first_requests 和 first_tokens（首次严格节省的月请求及基础 Token，若不存在均为 null）、
  feasible（存在且峰值容量可达的布尔值）。

## 资源索引

- `engine.py` 提供命令行、内置演示及中文报告。
- `test_engine.py` 覆盖成本、边界、输入及真实进程退出码。
