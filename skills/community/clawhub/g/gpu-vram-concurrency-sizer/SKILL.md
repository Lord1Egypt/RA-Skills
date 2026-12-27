---
name: gpu-vram-concurrency-sizer
display_name: 企业大模型与多路视频 AI 推理 GPU 显存占用（KV Cache/量化）、并发配比与算力选型核算器
version: "1.0.0"
description: Estimate LLM and video inference VRAM, GPU and server lower bounds, and tensor parallel constraints.
description_zh: 按量化精度、上下文、并发与视频路数核算安全显存余量，检查张量并行约束和显存不足风险。
examples_zh:
  - 比较两种权重量化方案的显存需求。
  - 增加视频路数后，现有卡数能否满足安全预算？
---

# 推理显存与并发选型

适用于采购前容量估算、扩容和并发方案比较。每项方案独立计算，所有配置及安全阈值均为**拟议 / PENDING_POLICY_PARAM**。仅供辅助估算，非最终审计结论。

## 命令

在仓库根目录使用 Python 3.10+。将下例保存为当前目录的 input.json。

```sh
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。有效输入默认返回 0，加 `--strict-exit` 后任一 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。输入或参数错误向标准错误输出提示并返回 1，整批无报告。

## 输入

```json
{
  "scenarios": [
    {
      "id": "EDGE",
      "params_b": 8,
      "precision": "INT8",
      "layers": 10,
      "kv_heads": 5,
      "head_dim": 100,
      "ctx_len": 1000,
      "kv_bytes": 1,
      "concurrency": 10,
      "activation_gb": "0.2",
      "runtime_gb": "0.2",
      "gpu_count": 1,
      "single_gpu_vram_gb": 10,
      "gpus_per_server": 4,
      "tensor_parallel": 1
    }
  ]
}
```

UTF-8 JSON 根对象仅含 scenarios 数组（1 至 1000 项）。禁止重复键、未知字段和重复方案编号。数值可用有限 JSON 数字或普通十进制字符串（可带负号，整数部分 1 至 9 位），值在 [0, 10⁹)，展开后最多 9 位小数，负零归零，拒绝布尔值。除注明可选外均必填。

|字段|含义与约束|
|---|---|
|id|唯一字符串，1 至 16 个大写英文字母|
|params_b|正数，十亿参数为单位|
|precision|字符串 FP16、BF16、INT8、INT4 分别按 2、2、1、0.5 字节计|
|layers、kv_heads、head_dim|正整数，层数、每层 KV 头数、头维度|
|ctx_len、concurrency|正整数，每序列峰值令牌数、同时驻留序列数|
|kv_bytes|每个 KV 元素字节数，限 0.5、1、2、4，与权重精度独立|
|activation_gb、runtime_gb|非负数，整组峰值激活和运行时额外显存，按部署估算填入|
|streams、vram_per_stream_gb|可选，默认各为 0，视频路数为整数，单路显存为数值，两者同时为正或同时为零|
|gpu_count、gpus_per_server|正整数，已配总卡数、每台可装卡数|
|single_gpu_vram_gb|正数，同规格单卡物理显存|
|tensor_parallel|正整数，单模型副本使用的并行卡数|
|safe_utilization_cap|可选，安全利用率比例 (0,1]，默认 0.85，拟议 / PENDING_POLICY_PARAM|

## 输出与边界

JSON 根字段 policy 和 disclaimer 为政策标记与辅助工具免责声明字符串，scenarios 为依输入顺序排列的结果数组。各项包含以下全部字段。GB 采用十进制，每 GB 为 10⁹ 字节。所有显存值及比例输出普通十进制字符串，计数输出整数。Decimal 精度 96 位，ROUND_HALF_UP，不预先舍入。

|结果字段|规则|
|---|---|
|id、precision、concurrency、streams、gpu_count、gpus_per_server、tensor_parallel、safe_utilization_cap|对应输入或生效默认值|
|weights_gb|params_b × 对应权重字节数|
|kv_per_sequence_gb|2 × layers × kv_heads × head_dim × ctx_len × kv_bytes ÷ 10⁹|
|kv_total_gb|单序列 KV × concurrency|
|activation_gb、runtime_gb|输入的额外开销|
|video_gb|streams × vram_per_stream_gb|
|peak_gb|权重、总 KV、激活、运行时、视频之和|
|safe_capacity_gb、headroom_gb|单卡安全容量为单卡物理显存乘安全比例，总预算为单卡安全容量乘已配卡数，余量为总预算减峰值|
|min_gpu_count、min_server_count|峰值除以单卡安全容量向上取整，再除以每台可装卡数向上取整|
|tp_feasible|布尔值，以下三项 TP 检查全部通过为真，仅针对模型|
|alerts|数组，每项含字符串 level、code、message（级别、代码、中文说明），无告警为空数组|

|条件|级别和代码|
|---|---|
|并行卡数超过已配卡数|CRITICAL TP_COUNT|
|KV 头数不能被并行卡数整除|CRITICAL TP_HEADS|
|峰值扣除视频后超过并行卡数乘单卡安全容量|CRITICAL TP_OOM|
|混合峰值小于总预算|无总量告警，独立检查 TP|
|混合峰值等于总预算|WARNING NO_HEADROOM|
|混合峰值大于总预算|CRITICAL OOM|

示例单序列 KV 为 0.01 GB，峰值和预算均为 8.5 GB，余量为 0，至少 1 卡、1 台，只有 NO_HEADROOM，严格模式返回 0。

卡数与台数是理想均分的容量下限。单副本假设 KV 头均分，允许跨机，不模拟复制、逐路放置、通信、吞吐或延迟。量化元数据、碎片和框架工作区需在额外开销中自行计入。安全预算超限提示风险，实际可部署性需逐卡压测确认。
