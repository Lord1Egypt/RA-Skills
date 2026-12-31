---
name: gpu-roofline-balance
display_name: "算子屋顶线带宽瓶颈测算"
version: "1.0.0"
description: "Estimate serial GPU kernel time bounds and identify compute or memory bandwidth limits."
description_zh: "按运算次数、传输字节、峰值算力与带宽测算串行算子耗时下界，识别带宽或算力瓶颈。"
---
# 算子屋顶线带宽瓶颈测算

适用于采购方案参数复核、算子优化前的理论瓶颈初筛。仅供辅助测算，理论下界不代表实测性能，不作为最终审计或验收结论。
未确认的参数或阈值均标记为**拟议 / PENDING_POLICY_PARAM**。拐点由输入计算，无额外经验阈值。

## 使用示例

在技能目录中用 Python 3.10+ 运行。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "peak_ops_per_second": "8000000000000",
  "bandwidth_bytes_per_second": 500000000000,
  "kernels": [
    {"id": "读取", "operations": 8000000, "bytes": 4000000},
    {"id": "乘加", "operations": 128000000, "bytes": 4000000}
  ]
}
```

示例拐点为 16 op/B，强度分别为 2 和 32 op/B，依次受带宽和算力限制。串行下界为 0.000024000000 秒，退出 0。
演示另含零字节算子，严格模式退出 2。

- --demo 与 --input <路径> 必选其一。--format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。
- 成功输出报告返回 0。开启 --strict-exit 且有 CRITICAL 返回 2。参数、文件或输入错误向标准错误输出提示并返回 1。

## JSON 输入

UTF-8 对象，可带 BOM。每层仅允许列出的字段，全部必填，禁止重复键。
数值可用 JSON 数字或等价十进制字符串，整数部分最多 48 位，小数部分最多 24 位。
仅接受 ASCII 数字、可选前置负号及可选小数部分，禁止多余前导零、空白、指数、非有限值及布尔值。负零归零。

|字段|含义与约束|
|---|---|
|peak_ops_per_second|峰值算力 P，op/s|
|bandwidth_bytes_per_second|峰值带宽 W，B/s|
|kernels|按串行顺序排列的 1 至 10000 个对象|
|kernels[].id|唯一字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、点、短横线或 U+4E00 至 U+9FFF 汉字|
|kernels[].operations|运算次数 O，非负整数，允许全零小数部分|
|kernels[].bytes|传输字节 B，非负整数，允许全零小数部分|

## 规则与边界

强度为 O/B，拐点为 P/W，单位均为 op/B。计算时间 O/P，传输时间 B/W。假定同一算子内计算与传输可完全重叠，算子之间串行。
以精确交叉乘积判断，串行时间为各行较大时间之和，汇总前不舍入。

|条件|binding 或 CRITICAL 代码|
|---|---|
|O×W < B×P|MEMORY，带宽受限，含零运算且字节为正|
|O×W = B×P|BALANCED，均衡|
|O×W > B×P|COMPUTE，算力受限|
|P ≤ 0|NONPOSITIVE_PEAK|
|W ≤ 0|NONPOSITIVE_BANDWIDTH|
|B = 0|ZERO_BYTES|

异常优先于比较。非正峰值使拐点与全部行的时间、制约资源为 null。零字节使该行强度、时间、制约资源为 null。任一异常使总时间为 null。
负次数、负字节、非整数计数及重复 ID 属于输入错误。

## JSON 输出

- skill_id 固定为 450_gpu_roofline_balance。policy 为拟议 / PENDING_POLICY_PARAM。disclaimer 为辅助工具声明。
- peak_ops_per_second、bandwidth_bytes_per_second 为规范化十进制字符串。ridge 为拐点，serial_s 为串行总耗时下界。
- kernels 为原序数组，每项含 id、整数字符串 operations 和 bytes、强度 intensity、计算秒数 compute_s、传输秒数 transfer_s、耗时下界秒数 bound_s 及 binding。
- 强度、拐点和时间使用 Decimal 按 ROUND_HALF_UP 保留 12 位小数，输出字符串或上述 null。显示值相等不保证实际均衡。
- alerts 为数组，无异常时为空。每项含 level（CRITICAL）、code（见表）、message（中文说明）、id（算子标识，全局异常为 null）。

使用同一精度的运算口径与同一存储层级的流量和带宽。模型未计启动开销、资源争用或峰值利用率损失。

## 资源索引

- engine.py 提供离线命令行与脱敏演示。
- test_engine.py 提供标准库单元测试和命令行验证。
