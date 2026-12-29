---
name: parallelism-mfu-collectives
display_name: "多卡训练通信开销与算力利用率"
version: "1.0.0"
description: "Compare offline parallel layouts, exposed communication, pipeline bubbles, MFU and token costs."
description_zh: "核对训练集群并行维度，估算通信与气泡，按每 token 成本筛选可行方案。"
---
# 多卡训练通信开销与算力利用率

用于集群采购比选、报价复核和训练步时核验。仅作采购测算辅助工具，须经专业复核，不构成最终审计或采购结论。
全部模型假设、判定规则和默认或自定义阈值均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录运行，示例文件名为 `input.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，路径 `-` 读取标准输入。
`--format json|md` 默认 md。输入或参数错误返回 1，错误写入标准错误。
成功生成报告默认返回 0，启用 `--strict-exit` 后任一 CRITICAL 返回 2，只有 WARNING 或无预警仍返回 0。
演示含正常、告警和卡数冲突三种方案，严格模式返回 2。

```json
{
  "useful_flops": "40000000000000",
  "tokens": 8192,
  "min_mfu": "0.3",
  "layouts": [
    {
      "id": "A", "devices": 8, "dp": 2, "tp": 2, "pp": 2,
      "microbatches": 8, "step_ms": 100, "peak_tflops": 100,
      "collective_gb": 4, "bandwidth_gbps": 100,
      "overlap": "0.5", "hourly_cost": 12
    }
  ]
}
```

示例返回 0，排名为 A。通信 40 ms，暴露 20 ms，气泡约 8.889 ms，MFU 为 0.5。

## 输入约定

UTF-8 JSON 对象，允许 BOM。拒绝重复键、多余字段、布尔数值、非有限值及数字或数值字符串中的科学计数法。
字段名与字段值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的字符。
数值可用 JSON 数字或相同写法的字符串，整数部分最多 30 位，小数最多 12 位，无前导零、空格或加号。
负零归零。除 min_mfu 外均必填。

|根字段|含义与范围|
|---|---|
|useful_flops|每步全局有效浮点运算次数，正数|
|tokens|每步全局有效 token 数，正整数|
|min_mfu|拟议 / PENDING_POLICY_PARAM，闭区间 [0,1]，默认 0.3|
|layouts|非空方案对象数组，所有方案共用同一负载|

|方案字段|含义与范围|
|---|---|
|id|区分大小写且唯一，1 至 64 位，首字符为 ASCII 字母、数字或汉字（一至鿿），后续还可用 _ . -|
|devices|实际参与且计费的卡数，正整数|
|dp, tp, pp|数据、张量、流水线并行度，各为正整数|
|microbatches|每条流水线每步微批数，正整数|
|step_ms|已包含通信与气泡的整步时间，正数，毫秒|
|peak_tflops|同一计算精度的单卡峰值，正数，TFLOP/s|
|collective_gb|每步关键路径集合通信实际传输量，非负，十进制 GB，已含算法与轮次影响|
|bandwidth_gbps|对应有效带宽，正数，十进制 GB/s（字节）|
|overlap|通信已隐藏比例，[0,1]|
|hourly_cost|单卡每小时成本，非负，元|

## 输出与规则

Markdown 在方案表、成本排名和风险提示中均用行内代码显示方案 id，例如 `1.` → `A.B` → `A._B_`。
排名仅列可行方案，无可行项时显示“无可行方案”。气泡无法估算时显示“无法估算”。

### JSON 输出

根字段 title、policy、disclaimer 为标题、拟议标识及免责声明，min_mfu、useful_flops、tokens 回显生效值。
layouts 按输入顺序给出下表字段。ranking 为可行方案 id 数组，按未舍入的元/token 升序，同价按 id 码点升序，无可行项为 []。
数值均输出普通十进制字符串，Decimal 精度 256，ROUND_HALF_UP，保留 18 位小数，小量按需扩展至 18 位有效数字，去掉小数尾零。

|方案输出|计算或含义|
|---|---|
|id, devices, required_devices|标识、实配卡数、dp × tp × pp|
|collective_ms|1000 × collective_gb / bandwidth_gbps|
|exposed_ms|collective_ms × (1 − overlap)|
|bubble_ms|(step_ms − exposed_ms) × (pp − 1) / (microbatches + pp − 1)，剩余时间为负时为 null|
|peak_flops|devices × peak_tflops × 10⁹ × step_ms|
|mfu|useful_flops / peak_flops，不截断|
|cost_per_token|hourly_cost × devices × step_ms / (3600000 × tokens)|
|feasible|布尔值，无 CRITICAL 为真|
|alerts|数组，每项含 level、code、message 三个字符串，无预警为空数组|

以下比较均在显示舍入前进行。冲突项的指标仅供诊断。

|code|触发条件|level|
|---|---|---|
|DEVICE_MISMATCH|required_devices 小于或大于 devices|CRITICAL|
|PEAK_EXCEEDED|mfu > 1|CRITICAL|
|NO_COMPUTE_TIME|exposed_ms ≥ step_ms|CRITICAL|
|TIME_CONFLICT|剩余时间为正且 mfu ≤ 1，但有效 FLOPs 大于扣除暴露通信与气泡后的峰值容量|CRITICAL|
|LOW_MFU|mfu < min_mfu，等于时不触发|WARNING|

假设同型卡、均衡流水级、非交错调度，暴露通信独占时间。重叠比例由输入提供。
不推断链路拓扑、轮次、显存可行性、实测性能或隐含费用。应核对通信量、带宽、计价与计算精度口径。

## 资源索引

- `engine.py` 离线 CLI 和内置演示，Python 3.10+ 标准库。
- `test_engine.py` 单元测试、文档样例与 CLI 验证，全部在当前进程内运行。
