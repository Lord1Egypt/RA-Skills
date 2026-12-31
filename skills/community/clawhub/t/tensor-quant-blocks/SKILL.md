---
name: tensor-quant-blocks
display_name: "分块量化权重存储核算"
version: "1.0.0"
description: "Estimate packed matrix storage, separate padding from metadata, and check an optional byte budget."
description_zh: "按矩阵层核算量化块、整字节打包、行对齐及总预算。"
---
# 分块量化权重存储核算

适用于量化布局选型、权重文件容量预估及填充开销复核。
仅作存储估算辅助工具，不构成最终审计结论。
仅计算固定宽度的密集矩阵，不含文件头、层间间隙、索引、运行时缓存或额外压缩。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 `input.json` 即可复算。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--format` 取 json（默认）或 md。
输入或参数错误返回 1，诊断写入标准错误。成功默认返回 0。
加 `--strict-exit` 时仅 CRITICAL 返回 2，仍输出完整报告。
演示场景占用 622592 字节，超过拟议预算 600000 字节。

```json
{
  "budget_bytes": 16,
  "layers": [
    {"id": "层甲", "rows": 2, "cols": 4, "block_width": 3,
     "bit_depth": 3, "metadata_bytes": 1, "row_alignment": 4}
  ]
}
```

示例每行 2 块，每块载荷 2 字节，加元数据后 3 字节。行长从 6 对齐到 8 字节。
全层有效 24 位，尾块、打包、对齐分别补 12、28、32 位，另有 4 字节元数据。
总计 16 字节，状态 WARN，严格模式返回 0。

## JSON 输入

顶层对象仅含必填非空数组 `layers` 和可选非负整数 `budget_bytes`（总预算，字节）。
各层对象必须且只能包含以下字段。禁止重复键。

|字段|约束|
|---|---|
|id|区分大小写的唯一非空字符串，无首尾空白、C0、DEL、C1、行或段分隔符及孤立代理码位|
|rows、cols|矩阵行数、列数，均为正整数|
|block_width、bit_depth|每块元素数、每元素位数，均为正整数|
|metadata_bytes|每块元数据字节数，非负整数|
|row_alignment|行对齐字节数，任意正整数|

整数可用 JSON 数字或十进制字符串，整数部分 1 至 64 位 ASCII 数字，
允许负零和全零小数部分。字符串允许前导零，不接受空白或正号。
拒绝布尔值、非有限值、科学计数法及非整数。

## 计算与边界

每行独立分块，末块按满块存储。每块单独向上取整到字节，再加元数据。
行末补齐到对齐单位的整数倍，包括最后一行。所有计数均为精确整数，
Decimal 精度 256，舍入模式 ROUND_HALF_UP。预算均为拟议 / PENDING_POLICY_PARAM，无默认预算。

|条件|结果|
|---|---|
|列数小于、等于、略大于一块宽度（多 1）|分别为 1、1、2 块|
|块位数或行字节数恰好整除对应单位|该项补位为 0|
|未设预算或总字节数 < 预算|OK|
|总字节数 = 预算|WARN|
|总字节数 > 预算|CRITICAL|

## JSON 输出

顶层 `title` 为技能名，`policy` 为拟议标记，`disclaimer` 为辅助工具声明，
`status` 为上表状态，`budget_bytes` 为预算（未设置时为 null）。
`layers` 按输入顺序返回各层，`totals` 逐项累加下表中的汇总字段。
所有数值输出为无小数点的十进制字符串，负零归零。

|层字段|含义|汇总|
|---|---|---|
|id|输入标识|否|
|blocks_per_row|列数除以块宽向上取整|否|
|payload_bytes_per_block|块宽乘位深除以 8 向上取整|否|
|block_bytes|块载荷字节加每块元数据字节|否|
|raw_row_bytes|每行块数乘含元数据块字节|否|
|row_stride_bytes|对齐后行字节数|否|
|useful_bits|行数 × 列数 × 位深|是|
|tail_padding_bits|所有尾块空位数 × 位深|是|
|packing_padding_bits|每块整字节补位 × 总块数|是|
|alignment_padding_bits|每行对齐新增字节 × 行数 × 8|是|
|padding_bits|以上三项补位之和|是|
|metadata_bytes_total|总块数 × 每块元数据字节|是|
|total_bytes|行跨度 × 行数|是|

核对式为总字节数 × 8 = 有效位 + 总补位 + 元数据总字节 × 8。

## 资源索引

- `engine.py` 提供离线计算、内置演示与中文 Markdown 报告。
- `test_engine.py` 覆盖布局边界、输入校验和命令行退出码。
- `SKILL.md` 说明参数与复算方法。
