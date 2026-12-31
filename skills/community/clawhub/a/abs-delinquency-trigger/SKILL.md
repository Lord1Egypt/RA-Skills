---
name: abs-delinquency-trigger
display_name: "证券化逾期触发与解除核算"
version: "1.0.0"
description: "Pool monthly principal over rolling windows and track ABS delinquency triggers and releases."
description_zh: "按完整滚动窗口汇总逾期与合格本金，核对触发、连续达标解除及锁定月份。"
---
# 证券化逾期触发与解除核算

适用于单一资产池的月度监测与历史复算。仅作辅助核算，不构成最终审计结论。
所有窗口、阈值和连续期数均为拟议 / PENDING_POLICY_PARAM，须按实际文件另行确认。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。将下方输入保存为 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json
```

必须且只能选择 --demo 或 --input 路径。--format 可选 md（默认）或 json。
--strict-exit 启用后，历史上有任一 CRITICAL 即返回 2，即使期末已解除。
其余成功运行返回 0。参数或输入错误返回 1，错误写入标准错误。-h 或 --help 查看帮助。

```json
{
  "lookback": 2,
  "trip": "0.05",
  "cure": "0.03",
  "cure_count": 2,
  "months": [
    {"month":"2025-01","delinquent":80,"eligible":1000},
    {"month":"2025-02","delinquent":20,"eligible":1000},
    {"month":"2025-03","delinquent":10,"eligible":1000},
    {"month":"2025-04","delinquent":10,"eligible":1000}
  ]
}
```

示例三个窗口的逾期率依次为 0.050000、0.015000、0.010000。
2 月触发，2 月和 3 月锁定，4 月解除。示例文件命令未开启严格模式，返回 0。

## 输入约束

UTF-8 JSON 对象，允许 BOM。示例中的字段全部必填，禁止额外字段或重复键。
数值可用普通十进制 JSON 数字或字符串，整数部分 1 至 60 位，小数部分如有则 1 至 30 位。
仅用 ASCII 数字，允许负零。拒绝负值、布尔值、指数、非有限数、空白和控制字符。

|字段|要求|
|---|---|
|lookback|正整数，窗口月数，不能超过记录数|
|trip、cure|比例，0 ≤ cure < trip ≤ 1，0.05 表示 5%|
|cure_count|连续达标窗口数，正整数，可超过已观测窗口数|
|months|按月连续升序的非空对象数组|
|month|唯一月份字符串 YYYY-MM，年份 0001 至 9999，月份 01 至 12|
|delinquent、eligible|同单位的月度逾期本金和合格本金，0 ≤ delinquent ≤ eligible 且 eligible > 0|

## 规则与边界

初始未锁定，不推断起始月之前的状态。每月向前取含当月的完整窗口，前期不足窗口时不输出。
逾期率 R 为窗口逾期本金合计除以合格本金合计。用精确交叉乘积判定，展示时才按 ROUND_HALF_UP 保留六位小数。

|月初状态|条件|月末处理|
|---|---|---|
|未锁定|R < trip|保持未锁定，连续期数为零|
|未锁定|R ≥ trip|TRIP，记录 CRITICAL，当月锁定|
|锁定|R ≥ cure|连续期数归零，保持锁定，不重复告警|
|锁定|R < cure|连续期数加一，达到 cure_count 当月 RELEASE，未达到则继续锁定|

解除月展示达标期数，下月重新计数。解除后可再次触发。cure 为零时无法自然解除。
工具不验证底层资产真实性，不自动补月或执行资金分配。

## JSON 输出

|顶层字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议标记和辅助核算声明|
|lookback、cure_count|整数，回显窗口和连续期数|
|trip、cure|十进制字符串，回显精确阈值|
|windows|按末月升序的完整窗口对象数组|
|locked_months|月末仍锁定的月份字符串数组，含触发月，不含解除月|
|alerts|触发对象数组，每项含 level（CRITICAL）、month（触发月份）、code（TRIP），均为字符串|
|locked|布尔值，期末是否锁定|

每个窗口含 start 和 month（起止月份字符串）、delinquent 和 eligible（精确合计十进制字符串）、
ratio（六位小数比例字符串）、event（NONE、TRIP 或 RELEASE）、cure_streak（连续达标期数整数）、
locked（月末锁定布尔值）。无事件时 event 为 NONE，空列表输出 []。

## 资源索引

- engine.py 提供离线命令行、演示和报告。
- test_engine.py 提供边界与命令行回归测试。
