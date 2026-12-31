---
name: gpu-tensor-parallel-shards
display_name: "张量并行分片补齐开销核算"
version: "1.0.0"
description: "Map equal tile-aligned matrix shards and calculate padding and extra weight bytes."
description_zh: "按行或列切分单个矩阵，核算设备补齐量并对照可选字节预算。"
---
# 张量并行分片补齐开销核算

适用于比较张量并行方案、排查尾片空置和复核权重预算。仅作辅助核算，不构成最终审计结论。

## 使用示例

在技能目录执行。将下方对象保存为 UTF-8 的 `input.json`（可带 BOM）。

```json
{
  "rows": 3,
  "columns": 7,
  "split_axis": "columns",
  "device_count": 2,
  "tile_multiple": 4,
  "bytes_per_element": "2.0",
  "device_ids": ["A", "B"],
  "max_extra_bytes": 6
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例每片宽 4，A 覆盖 [0, 4)，B 覆盖 [4, 7)，分别补齐 0 和 3 个元素。
额外权重 6 字节，增幅 14.29%，恰好达到预算，提示 WARNING，退出 0。
内置演示超预算，后两条命令分别退出 0 和 2。

`--input 路径` 与 `--demo` 必选其一。`--format` 可选 json 或 md，默认 md。
`--strict-exit` 仅在 CRITICAL 时将成功输出后的退出码从 0 改为 2。
输入或参数无效时向标准错误输出提示并退出 1。`-h` 或 `--help` 查看帮助。

## JSON 输入

仅接受一个对象，拒绝重复键和未知字段。数值可用 JSON 数字或普通十进制字符串，
整数和小数部分各最多 32 位，仅限 ASCII 数字，可有前置负号和小数点，禁止指数、空白、布尔值和非有限值。
负零按零处理。整数允许全零小数部分。

|字段|约束|
|---|---|
|rows、columns|必填，正整数行数、列数|
|split_axis|必填，rows 切行，columns 切列|
|device_count|必填，正整数，输出容量上限 65536 台|
|tile_multiple|必填，正整数，每片对齐倍数|
|bytes_per_element|必填，正十进制数，允许小数表示平均存储字节|
|device_ids|可选，按分片顺序给出与设备数等长的字符串数组，区分大小写且唯一，每项匹配 `[A-Za-z0-9_-]{1,64}`，默认从 gpu0 起依次编号|
|max_extra_bytes|可选，非负十进制字节预算，省略时不检查预算，拟议 / PENDING_POLICY_PARAM|

## 计算规则和边界

设切分轴长度为 L，另一个维度为 H，设备数为 N，对齐倍数为 T。
每片最小宽度 W = ceil(L / (N × T)) × T。仅在轴末尾补齐。
第 i 片从 0 编号，原始范围为 [min(i × W, L), min((i + 1) × W, L))。
每片补齐元素为 (W − 原始范围长度) × H，全空片为 [L, L)。
总补齐元素为 (N × W − L) × H，乘每元素字节得额外权重字节。
增幅为 (N × W − L) × 100 / L，按 ROUND_HALF_UP 保留两位小数。预算比较使用精确字节值。

|条件|结果|
|---|---|
|无补齐，包括预算为零|无告警|
|有补齐，预算未设、额外字节小于或等于预算|WARNING / PADDING|
|额外字节大于预算|CRITICAL / EXTRA_BYTES_OVER_LIMIT|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议 / PENDING_POLICY_PARAM 标识和辅助核算声明字符串。
- `rows`、`columns`、`device_count`、`tile_multiple` 为整数，`split_axis` 为原轴名。
- `bytes_per_element`、`max_extra_bytes`、`extra_weight_bytes` 为十进制字符串，去掉小数末尾零。未设预算返回 null。
- `shard_width`、`padded_axis_size`、`total_dummy_elements` 分别为整数片宽、补齐后轴长和总补齐元素数。
- `overhead_pct` 为两位小数的百分数字符串，不含百分号。
- `shards` 按设备顺序列出对象，含字符串 `device_id` 和整数 `start`、`end`、`dummy_elements`。
- `alerts` 为空数组或含一个对象，含字符串 `level`、`code`、`message`。

仅估算稠密矩阵等宽连续分片的理论权重开销，不含打包取整、元数据、通信、激活或运行时分配开销。

## 资源索引

- `engine.py` 为 Python 3.10+ 标准库命令行入口。
- `test_engine.py` 包含边界、示例和命令行回归测试。
