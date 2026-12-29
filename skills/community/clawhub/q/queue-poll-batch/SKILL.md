---
name: queue-poll-batch
display_name: "批量轮询等待时间模拟"
version: "1.0.0"
description: "Simulate single-worker FIFO batches and flag unordered arrivals."
description_zh: "按容量与超时模拟单线程批量派发，核算逐项、逐批及总等待，标记逆序到达。"
---
# 批量轮询等待时间模拟

适用于离线复核轮询配置、排查到达顺序和比较等待时间。所有配置参数均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助模拟，须经人工复核，不构成最终审计结论。单工作线程、固定每批处理时长，不模拟重试、并发或网络延迟。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。将下例保存为 UTF-8 文件 `input.json`。

```json
{
  "batch_cap": "2.00",
  "timeout": 3,
  "processing_duration": "4",
  "arrivals": [
    {"id": "A", "time": 0},
    {"id": "B", "time": 3},
    {"id": "C", "time": 5}
  ]
}
```

```text
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件中首批在第 3 秒满批，等待合计 3 秒。C 在第 7 秒开批，第 10 秒派发，等待 5 秒。
`total_wait` 为 `"8.00"`，退出 0。内置演示第 4 项逆序，稳定排序后总等待为 9.00 秒。

- `--demo` 与 `--input <path.json>` 必选其一，`--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。
- 正常或仅警告退出 0。存在 CRITICAL 时仍输出报告，启用 `--strict-exit` 退出 2，否则退出 0。参数或输入错误写入标准错误并退出 1。

## JSON 输入

所有字段必填，拒绝重复键或额外字段。时间统一为秒。数值可用 JSON 数字或十进制字符串，
整数部分 1 至 40 位 ASCII 数字，可附 1 至 18 位小数，非负，负零归零。
拒绝布尔、空白、正号、指数和非有限值。位数限制用于计算精度控制。

|字段|约束|
|---|---|
|batch_cap|正整数，允许小数部分全零|
|timeout|从开批起算的超时时长|
|processing_duration|每批派发后的处理时长|
|arrivals|非空对象数组，按原始顺序检查|
|arrivals[].id|唯一字符串，区分大小写，1 至 64 个英文字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|arrivals[].time|相对零点的到达时间|

## 规则与边界

每处相邻时间下降均记录 CRITICAL，再按时间稳定排序。同刻按输入顺序。初始空闲时刻为 0。
开批取空闲时刻与队首到达时间的较晚者，截止时刻为开批加超时。

|条件|处理|
|---|---|
|到达 < 截止|按队列顺序取至容量上限|
|到达 = 截止|有余位即纳入，刚好满批按 FULL|
|到达 > 截止或容量已满|留给下一批|
|满批|开批与本批末项到达的较晚时刻派发，积压足量即刻派发|
|未满批|截止时派发，包括最后一批|

完成时刻为派发加处理时长，即下次空闲时刻。单项等待为派发减到达，包含前批占用时间。
全程 Decimal 精确累加，计算结果独立按 ROUND_HALF_UP 保留两位，展示值之和可能与总计略有差异。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议参数标记和人工复核声明|
|batch_cap、timeout、processing_duration|容量为整数，两个时长为未舍入十进制字符串|
|alerts|数组，正常为空。每项含 level（CRITICAL）、code（UNORDERED_ARRIVALS）、position（原序从 1 起的整数位置）、message（中文说明）|
|batches|按派发顺序排列的批次数组|
|batches[].open、dispatch、finish、batch_wait|每批开启、派发、完成、等待合计，均为两位小数字符串|
|batches[].reason|字符串 FULL 或 TIMEOUT|
|batches[].items|任务数组，每项含 id（原字符串）、time（未舍入到达时间字符串）、wait（两位小数等待字符串）|
|total_wait|全部任务等待之和，两位小数字符串|

## 资源索引

- `engine.py` 提供 CLI、模拟及中文报告。
- `test_engine.py` 提供边界、异常输入、示例与 CLI 回归测试。
