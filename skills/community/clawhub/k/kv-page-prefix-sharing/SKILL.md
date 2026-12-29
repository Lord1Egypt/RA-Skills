---
name: kv-page-prefix-sharing
display_name: "推理前缀共享显存页核算"
version: "1.0.0"
description: "Estimate KV memory by deduplicating full pages and reserving private tails per request."
description_zh: "按推理批次核算完整页复用、私有尾页与未共享基线的显存差额。"
---
# 推理前缀共享显存页核算

适用于已掌握完整 KV 页标识、尾部长度和页规格的推理容量复核。
仅作辅助核算，须人工复核，不构成最终审计结论。参数状态为拟议 / PENDING_POLICY_PARAM。
没有默认节省率门槛。页标识由调用方确认，工具不验证内容等价性、前缀链、
硬件布局或并发时序，不计元数据、分配器额外开销及副本。

## 使用示例

在仓库根目录运行 Python 3.10+。将以下内容保存为 `input.json`（UTF-8，可带 BOM）。

```json
{
  "batches": [
    {
      "batch_id": "A",
      "page_tokens": 16,
      "page_bytes": 4096,
      "requests": [
        {"request_id": "R1", "full_page_ids": ["P", "Q"], "tail_tokens": 17},
        {"request_id": "R2", "full_page_ids": ["P"], "tail_tokens": 1}
      ]
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例中两个请求分别预留 2 页和 1 页。完整页引用 3 次，去重后 2 页，其中共享 1 页。
物理占用 20480 字节，未共享 24576 字节，节省 4096 字节（16.67%）。
演示另含每页 token 数为零的批次 B。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
正常返回 0。指定 `--strict-exit` 且有 CRITICAL 时返回 2。参数、读取或输入错误返回 1，
错误写入标准错误流，不产生部分报告。`-h` 或 `--help` 查看帮助。

## JSON 输入

所有字段必填，拒绝额外字段和重复键。

|层级|字段及约束|
|---|---|
|根对象|batches 为非空批次数组|
|批次对象|batch_id 全局唯一，page_tokens 为每页 token 容量，page_bytes 为每页字节数，requests 为非空请求数组|
|请求对象|request_id 批内唯一，full_page_ids 为完整页 ID 数组（可空，单请求内不能重复），tail_tokens 为私有尾部 token 数，可跨多页|

ID 均为区分大小写的字符串，仅含 ASCII 字母、数字、下划线或短横线，不能为空。
三个数量字段接受非负整数或对应十进制字符串，允许全零小数部分，整数和小数部分各最多 64 位。
负零归零，不接受布尔值、指数、非有限数、正号或空白。

## 核算规则与边界

批次独立。同一批不同请求中的相同完整页 ID 只占一个物理页。私有页逐请求向上取整后相加。
设 T 为正的 page_tokens，L 为 tail_tokens。

|条件|处理|
|---|---|
|任一数量小于 0|输入错误|
|page_tokens 或 page_bytes 等于 0|每个零字段触发一条 CRITICAL，跳过本批核算，仍校验所有请求|
|L = 0|0 页|
|0 < L < T 或 L = T|1 页|
|T < L ≤ 2T|2 页，依此类推|
|未共享字节为 0|节省率为 null|

## JSON 输出

根对象包含 title、policy、disclaimer 和按输入顺序排列的 batches。
每批返回 batch_id、page_tokens、page_bytes、alerts、requests、totals。
数量和字节均为无小数位的十进制字符串。

- alerts 正常为空数组。每条含 level（CRITICAL）、code（ZERO_PAGE_SIZE）、field（零值字段名）、message（中文提示）。告警批次的 requests 为空数组，totals 为 null。
- requests 各项含 request_id、full_pages（完整页引用次数）、tail_tokens、private_pages（预留私有页数）。
- totals 对象的字段如下。

|字段|含义|
|---|---|
|full_page_refs|完整页引用总次数|
|unique_full_pages|所有不同完整页 ID 的数量|
|shared_pages|被至少两个请求引用的不同完整页 ID 的数量|
|private_pages|预留私有页总数|
|physical_bytes|(unique_full_pages + private_pages) × page_bytes|
|unshared_bytes|(full_page_refs + private_pages) × page_bytes|
|saved_bytes|unshared_bytes − physical_bytes|
|saved_pct|saved_bytes × 100 / unshared_bytes，ROUND_HALF_UP 保留两位小数的字符串，不含百分号，或 null|

## 资源索引

- `engine.py` 提供离线核算、演示和中文 Markdown 报告。
- `test_engine.py` 覆盖边界、输入校验、命令行和文档示例。
