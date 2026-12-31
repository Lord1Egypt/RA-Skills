---
name: rail-headway-compression
display_name: "铁路运行图压缩占用测算"
version: "1.0.0"
description: "Compress ordered train paths against prior block releases and report binding blocks and occupancy."
description_zh: "按列车次序和区段释放时间压缩运行图，核算研究时段占用比，定位制约发车的区段。"
---
# 铁路运行图压缩占用测算

适用于有序列车路径的间隔试算与时段容量初筛。仅供辅助测算，不作为最终审计结论或行车指令。
间隔及占用判定均为拟议 / PENDING_POLICY_PARAM。工具不核验真实信号、进路联锁、跨区段冲突或运行安全。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

必选且仅选 `--demo` 或 `--input <path.json>`，可选 `--format json|md`（默认 md）、`--strict-exit`。
`-h` 或 `--help` 查看帮助。输入错误写入标准错误并返回 1。有效输入默认返回 0。

```json
{
  "study_span": 20,
  "separation": "1.5",
  "trains": [
    {"train_id": "甲", "blocks": [
      {"block_id": "A", "entry": 0, "release": 5},
      {"block_id": "B", "entry": 4, "release": 12}
    ]},
    {"train_id": "乙", "blocks": [
      {"block_id": "A", "entry": 0, "release": 4}
    ]},
    {"train_id": "丙", "blocks": [
      {"block_id": "A", "entry": 0, "release": 6},
      {"block_id": "B", "entry": "1.5", "release": 10}
    ]}
  ]
}
```

示例与演示一致。发车时刻依次为 0、6.5、12 分钟。丙受 A、B 同时约束，B 在第 22 分钟最后释放，占用比 1.1，判为 CRITICAL。

## 输入约定

UTF-8 JSON（可有 BOM），各层仅允许示例中的必填字段，禁止重复键。

|层级|字段与含义|
|---|---|
|根对象|study_span 为正研究时长，separation 为非负统一间隔，trains 为按发车顺序排列的非空数组|
|列车|train_id 全局唯一，blocks 为按路径排序的非空数组|
|区段|block_id 同车唯一，entry、release 是相对该车发车的非负分钟偏移，进入不得晚于释放|

分钟数接受普通十进制 JSON 数字或数字字符串，整数部分 1 至 30 位，可带 1 至 18 位小数。
负零归零，拒绝布尔、指数和非有限值。ID 为非空字符串，区分大小写，不允许首尾空白、C0、DEL、C1、行或段分隔符和孤立代理码。
同车各区段的进入、释放偏移各自非递减，允许重叠及零时长。跨车相同 ID 表示共享区段。

## 规则与边界

首车发车为零。每个共享区段给出下界，等于该段所有前车最晚释放时刻加间隔再减本车进入偏移。
取前车发车时刻与所有下界的最大值，允许同刻发车。所有达到该值的区段均列为约束区段。
全图最晚释放时刻除以研究时长得到占用比，不封顶。仅在输出时按 ROUND_HALF_UP 保留至多六位小数。

|末次释放与研究时长比较（未舍入）|status|开启 --strict-exit 的退出码|
|---|---|---|
|小于|OK|0|
|等于|WARNING|0|
|大于|CRITICAL|2|

## JSON 输出

数值均为普通十进制字符串，去掉小数末尾的零。所有时刻以首车发车为原点，单位为分钟。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助工具声明，均为字符串|
|study_span、separation|研究时长与统一间隔|
|last_release、occupancy_ratio、status|全图末次释放、占用比（非百分数）、判定字符串|
|last_blocks|末次释放的全部区段 ID 数组，按首次出现排序|
|schedule|按输入顺序的列车对象数组|
|schedule[].train_id、start、binding_blocks|列车 ID、发车时刻、按路径排列的约束区段 ID 数组（可空）|
|schedule[].blocks|区段对象数组，每项含 block_id、entry、release，后两项为压缩后的绝对时刻|

## Markdown 输出

报告列出研究时长、最小间隔、末次释放时刻与区段、占用比和判定。运行图表格按列车及路径顺序逐区段列出发车、约束区段、进入和释放时刻。
末次释放区段和约束区段均以行内代码展示 JSON 数组，顺序与 JSON 输出一致。`["A、B"]` 表示一个区段，`["A", "B"]` 表示两个区段，`[]` 表示无约束区段。
数组内的竖线和反引号分别写作 `\u007c` 和 `\u0060`，避免破坏表格和行内代码。

## 资源索引

- `engine.py` 提供命令行、压缩计算及中文报告。
- `test_engine.py` 在同一进程内验证边界、格式、示例与退出码。
