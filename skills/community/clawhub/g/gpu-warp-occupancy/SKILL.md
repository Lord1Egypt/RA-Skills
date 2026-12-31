---
name: gpu-warp-occupancy
display_name: "显卡线程块驻留率核算"
version: "1.0.0"
description: "Estimate per-unit resident blocks, active warp fraction and tied resource limits."
description_zh: "根据线程束宽度、分配粒度和单元上限比较线程块配置，识别并列瓶颈与无法驻留的方案。"
---
# 显卡线程块驻留率核算

适用于核对单个计算单元的理论容量。各方案独立运行，设备上限和粒度均按**拟议 / PENDING_POLICY_PARAM**处理。
仅供辅助核算，不代表实测性能或最终审计结论。未模拟分区调度、逐束寄存器分配、额外单块限制或并发内核。

## 使用示例

在仓库根目录使用 Python 3.10+。将下列示例保存为 UTF-8 文件 `input.json`。

```json
{
  "device": {
    "warp_width": 32, "register_quantum": 256, "shared_quantum_bytes": 256,
    "max_blocks": 16, "max_warps": 64, "max_registers": 65536, "max_shared_bytes": 49152
  },
  "blocks": [
    {"id": "方案A", "threads_per_block": 129, "registers_per_thread": 33, "shared_bytes": 6145}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例每块占 5 束、4352 个寄存器、6400 字节共享内存。四项容量依次为 16、12、15、7 块。
共享内存限制驻留数为 7，活跃 35 束，占比 `0.546875`，状态 `OK`。

`--demo` 与 `--input 路径` 必选其一。`--format json|md` 默认 md。
正常返回 0。输入或参数无效时向标准错误输出提示并返回 1。
`--strict-exit` 使含任一 CRITICAL 的报告返回 2，内置演示包含此情形。未开启时报告仍标明冲突，返回 0。

## 输入约束

仅允许示例中的字段，全部必填。禁止重复键。数值可用 JSON 数字或字符串，限普通十进制整数，
整数部分 1 至 32 位，可带小数点和 1 至 32 个零。负零按零处理。禁止布尔值、科学计数、空白和非有限值。

- `device` 为对象。`warp_width` 是每束线程数，`register_quantum` 和 `shared_quantum_bytes` 分别是每块寄存器数量和共享字节的分配粒度，均为正整数。
- `max_blocks`、`max_warps` 是每单元块数和束数上限，均为正整数。`max_registers`、`max_shared_bytes` 是每单元寄存器数量和共享字节上限，均为非负整数。
- `blocks` 为非空对象数组。`id` 为区分大小写的唯一字符串，限 1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字。
- `threads_per_block` 为正整数。`registers_per_thread` 是每线程寄存器数，`shared_bytes` 是每块共享字节数，均为非负整数。

## 规则与边界

正粒度 q 下，单位数为 `(x + q - 1) // q`。线程数按束宽得到束数。
实际线程数乘每线程寄存器数得到整块原始寄存器数。寄存器和共享字节分别按各自单位数乘粒度对齐。

|条件|结果|
|---|---|
|用量为零|分配零，忽略对应限制，即使容量也为零|
|用量为 q−1、q、q+1 且 q 大于 1|分别分配 1、1、2 个单位|
|容量小于、等于、略高于单块用量且不足两块|分别容纳 0、1、1 块|
|多项同为最小值|保留全部并列瓶颈|
|最小值为零|CRITICAL，拒绝该方案，保留其他方案结果|

## JSON 输出

根对象含 `title`、`policy`、`disclaimer` 三个字符串，规范化整数对象 `device` 和按输入顺序排列的 `results` 数组。每项含

- `id` 和 `status`（OK 或 CRITICAL）。
- `allocated` 含每块整数 `warps`、`registers`、`shared`（字节）。
- `limits` 含 `blocks`（块数上限）、`warps` 和使用中的 `registers`、`shared`。各资源可容纳块数为容量整除每块用量。
- `resident_blocks` 为上述最小整数，`bottlenecks` 为达到最小值的键名数组，顺序同上。
- `active_warps` 为驻留块数乘每块束数的整数，`active_warp_fraction` 为活跃束数除以最大束数的六位小数字符串（Decimal，ROUND_HALF_UP）。CRITICAL 时两者均为 null。

## 资源索引

- `engine.py` 提供命令行、计算与报告。
- `test_engine.py` 覆盖边界、输入校验和命令行。
- `SKILL.md` 提供参数约定和可运行示例。
