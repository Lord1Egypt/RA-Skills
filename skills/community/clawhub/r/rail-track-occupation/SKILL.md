---
name: rail-track-occupation
display_name: "到发线最少股道与冲突核算"
version: "1.0.0"
description: "Allocate identical tracks and identify the first capacity overload."
description_zh: "按到发时刻和清空缓冲核算最少股道，列出首次超限的全部在场车次。"
---
# 到发线最少股道与冲突核算

适用于同质股道的时刻表初筛。可用股道数及前后缓冲均为拟议 / PENDING_POLICY_PARAM。
仅作辅助核算，不构成最终审计结论或行车调度指令。不处理进路、方向、长度或安全联锁约束。

## 使用示例

在技能目录运行，以下 UTF-8 JSON 可保存为 `input.json`。

```json
{
  "available_tracks": 1,
  "trains": [
    {"id":"甲","arrival":10,"departure":15,"buffer_before":1,"buffer_after":"0.5"},
    {"id":"乙","arrival":16,"departure":20,"buffer_before":1,"buffer_after":0}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

第一条命令分配甲、乙至 1、2 股，最少需 2 股，第 15 分钟首次超限，返回 2。
第二条使用独立演示，最少需 3 股，第 493 分钟 B、C、D 同时占用，返回 0。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
成功默认返回 0，加 `--strict-exit` 后仅 CRITICAL 返回 2。参数或输入错误写入 stderr 并返回 1。
`-h` 或 `--help` 查看帮助。

## 输入

示例所列字段全部必填，禁止多余字段和重复键。

- `available_tracks` 为非负整数，0 表示全部停用。`trains` 为非空对象数组。
- 每项 `id` 为唯一、可打印、首尾无空白的非空字符串，区分大小写。拒绝 C0、DEL、C1 等不可打印字符，即使使用 JSON 转义也不接受。
- `arrival`、`departure` 为同一时间原点起算的非负分钟，跨日须自行连续计时。
- `buffer_before`、`buffer_after` 为每列车到达前、出发后的非负缓冲分钟。
- 数值用普通十进制 JSON 数字或字符串，整数部分必填，整数及小数部分各最多 30 位 ASCII 数字。允许负零，拒绝布尔、指数和非有限值。

## 规则与边界

占用为 [arrival − buffer_before, departure + buffer_after)，起点可早于零。
按起点升序，同起点按 id 的 Unicode 码点顺序分配。从 1 开始取最小空闲股道，未空闲时新增编号。
仅当所有已开股道都在占用时才新增，故最终编号上限等于最大同时占用数，也是最少需求。

|条件|处理|
|---|---|
|出发早于到达或缓冲为负|拒绝，即使缓冲可抵消倒置|
|到发相等|仍计算缓冲，扩展后为空则不分配|
|前车结束小于或等于起点|先释放，可复用|
|前车结束大于起点|仍占用|
|同时占用小于或等于可用数|该时刻无超限|
|同时占用大于可用数|记录首次超限的整组车次，继续计算全程峰值|

## 输出

JSON 根对象字段如下，Markdown 展示同一结果。

- `title`、`policy`、`disclaimer` 为标题、拟议参数标识和辅助工具声明字符串。
- `available_tracks`、`minimum_tracks` 为可用和最少股道整数。`status` 为 OK 或 CRITICAL。
- `first_overload` 无超限为 null，否则含 `minute`（分钟字符串）、`count`（同时占用整数）、`train_ids`（按码点升序的全部在场 ID 数组）。
- Markdown 首次超限摘要通常用顿号分隔车次。若其中任一 ID 含顿号，则全部按相同顺序逐项列出，例如 `A、B` 和 `C` 分列两项。
- `assignments` 按分配顺序列出 `id`、`start`、`end`（起止分钟字符串）、`track`（整数，空区间为 null）。超过可用数的编号表示虚拟需求。
- Decimal 原值判定，仅输出分钟按 ROUND_HALF_UP 保留至多六位小数，去尾零，负零显示为 0。极短非空区间的显示端点可能相同。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 与脱敏演示。
- `test_engine.py` 提供边界、文档示例和命令行回归测试，全部在当前进程内运行。
