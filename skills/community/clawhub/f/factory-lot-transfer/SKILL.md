---
name: factory-lot-transfer
display_name: "工序转运批量重叠排程"
version: "1.0.0"
description: "Rank transfer lot sizes by exact makespan and transfer count, with station idle gaps."
description_zh: "拆分整批和尾批，模拟串行工位间的重叠加工，比较工期、批数与工位空闲时间。"
---
# 工序转运批量重叠排程

适用于单订单、固定工艺路线、每工位一台独占设备的转运批量选择。
仅供排程辅助测算，不作为最终审核结论或生产指令。
工期上限为拟议 / PENDING_POLICY_PARAM，无默认业务上限。

## 使用示例

在技能目录执行，必选且仅选 `--demo` 或 `--input <path.json>`。
`--format json|md` 默认 md，`--strict-exit` 可选，`-h` 或 `--help` 查看帮助。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input order.json --format json
```

将以下演示输入保存为 UTF-8 的 order.json（可带 BOM）。

```json
{
  "order_units": 10,
  "transfer_sizes": [4, 10],
  "max_hours": "7",
  "stations": [
    {"id": "加工", "setup_hours": "0.5", "unit_hours": "0.5"},
    {"id": "装配", "setup_hours": "0.25", "unit_hours": "0.25"}
  ]
}
```

批量 4 拆为 4、4、2 件，工期 6 小时，排名第一。整单转运需 8.25 小时，
超限 1.25 小时。演示严格模式返回 2，普通模式返回 0。

## JSON 输入

对象不接受重复键和额外字段。除 max_hours 外均必填。

|字段|约束|
|---|---|
|order_units|正整数件数|
|transfer_sizes|非空正整数数组，按数值去重校验，重复报错|
|stations|按工序顺序排列的非空对象数组|
|stations[].id|区分大小写的唯一字符串，1 至 64 位，限汉字 U+4E00 至 U+9FFF、ASCII 字母、数字、下划线、短横线|
|stations[].setup_hours|非负准备小时数|
|stations[].unit_hours|每件加工小时数，正数|
|max_hours|可选，拟议工期上限，正小时数|

数值允许 JSON 数字或普通十进制字符串，整数部分最多 30 位，小数最多 18 位。
拒绝布尔、非有限数、指数、空白、控制字符及非整数件数。整数允许 .00 后缀，
负零按零校验。技术容量为每个数组最多 50000 项，全部方案合计最多 50000 行批次工序明细。

## 计算与边界

各方案独立从 0 小时开始。按批次依次通过各工位，首工位上游完成时间为 0。
工位可用时间为上批在本工位的完成时间，首批为 0。
取上游完成和工位可用的较大值为就绪时间，减工位可用即空闲（含首批等待，不含末批后时间）。
仅首批就绪后计一次本工位准备，加工开始为就绪加准备，完成为加工开始加件数乘单件工时。
末批末站完成即工期。按精确工期、总批数、候选批量依次升序排名。
全程 Decimal，仅展示列 makespan_2dp 用 ROUND_HALF_UP 保留两位。

|边界|小于|等于|大于|
|---|---|---|---|
|批量与订单量|整批后仅在有余数时追加尾批|一整批|仅一个尾批|
|上游完成与工位可用|等工位|直接就绪|工位空闲等待|
|工期与拟议上限|通过|通过|CRITICAL|

不计运输、班次、故障、共享资源或缓冲区限制，仅比较输入候选。

## JSON 输出

- 根对象含 title、policy、disclaimer（标题、拟议标记和辅助声明字符串）、order_units、max_hours（未设为 null）、plans、alerts。
- plans 为排名数组。每项含 rank（从 1 起的整数）、transfer_size、full_transfers、remainder（尾批件数，无则为零）、transfer_count（含尾批）、batches（各批件数数组）、makespan_hours、makespan_2dp、operations。
- operations 按批次和工位排列。每行含 batch（从 1 起的整数）、station_id（字符串）、units、upstream_finish、available、idle_hours、setup_hours、run_start、run_hours、finish。时间均为小时。
- alerts 按排名列出所有超限方案，每项含 level（CRITICAL）、code（MAKESPAN_EXCEEDED）、transfer_size、excess_hours。未设上限或无超限时为空数组。
- 除 rank 和 batch 外，数值均输出为十进制字符串。除 makespan_2dp 固定两位外，省略小数尾零。
- 输入或参数错误返回 1。成功默认返回 0，严格模式下任一方案 CRITICAL 返回 2，否则返回 0。

## 资源索引

- `engine.py` 提供命令行、排程计算与报告。
- `test_engine.py` 提供标准库单元测试和命令行验证。
