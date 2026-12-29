---
name: flaky-quarantine-runners
display_name: "测试分片与不稳定用例隔离收益"
version: "1.0.0"
description: "Estimate retry time, schedule inseparable groups on compatible runners and compare quarantine costs and coverage offline."
description_zh: "依据首跑和重跑历史估算测试分片耗时、执行费用及整组隔离造成的覆盖损失。"
---
# 测试分片与不稳定用例隔离收益

适用于持续集成分片规划、重跑开销分析和隔离提案复核。仅作辅助测算，须由专业人员复核，不构成最终审计结论。
所有估算、调度、计费和隔离规则及上限均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。`--format` 可选 md（默认）或 json。
`-h` 或 `--help` 查看帮助。输入或参数错误返回 1。有效报告默认返回 0，
加 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。演示严格模式返回 2。

```json
{
  "runners": [{"id":"A","fee_per_minute":"0.25"},{"id":"B","fee_per_minute":"0.15"}],
  "tests": [
    {"id":"重连","group":"会话","compatible":["A","B"],"minutes":6,"runs":20,"retries":5},
    {"id":"登出","group":"会话","compatible":["B"],"minutes":1,"runs":20,"retries":0},
    {"id":"检索","group":"索引","compatible":["A","B"],"minutes":4,"runs":20,"retries":1}
  ],
  "quarantine":["重连"],
  "max_excluded":2
}
```

示例中会话组重跑 1.5 分钟，连带排除登出。完工时间从 8.5 降至 4.2 分钟，
费用从 2.33 降至 1.05 元。排除数等于上限，产生 WARNING，严格模式返回 0。

## 输入约束

UTF-8 JSON 对象，可带 BOM。示例各层字段全部必填，拒绝额外键和重复键。

- runners 为非空对象数组。id 为唯一执行器标识，fee_per_minute 为非负费率（元/分钟）。
- tests 为非空对象数组。id 为唯一用例标识，group 相同即不可拆分，独立用例使用独立组。
  compatible 为非空、不重复的已有执行器标识数组。minutes 为单次正耗时（分钟）。
  runs 为历史首跑正整数次数，retries 为其中发生一次重跑的次数，整数且介于 0 和 runs 之间（含两端）。
- quarantine 为提议隔离的已有用例标识数组，可空且不可重复。max_excluded 为允许排除的非负整数条数，无默认值。
- 标识符区分大小写，限 1 至 64 个英文字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字。
- 标识符和数值字符串均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码得到的控制字符。
- 数值用普通十进制 JSON 数字或对应字符串，整数部分最多 16 位，小数最多 6 位。
  接受整数值的小数写法，负零归零。数字和数值字符串均拒绝指数写法（e 或 E）。拒绝布尔值、空白包裹的数字串及非有限数。

## 计算规则与边界

1. 每次首跑最多重跑一次，重跑耗时与首跑相同。每例预计重跑分钟为 minutes × retries ÷ runs，
   ROUND_HALF_UP 至小数点后 6 位。组内串行累加首跑与重跑，兼容范围取交集。
2. 所有执行器从 0 开始空闲。按组总时长降序、组标识升序，选择最早空闲的兼容执行器，
   同时空闲取标识最小者（Unicode 码点序）。隔离后移除所有命中组，从零重新排程。
3. 最晚结束时间为完工分钟。累加各组总时长乘以所用执行器费率，方案总额 ROUND_HALF_UP 至分。
   节省为隔离前减隔离后，负数表示增加。全部排除后完工时间及费用均为零。

|条件|结果|
|---|---|
|排除数为 0|无覆盖告警|
|排除数大于 0 且小于或等于 max_excluded|WARNING / COVERAGE_LOSS|
|排除数大于 max_excluded|CRITICAL / LIMIT_EXCEEDED|
|任一组无共同执行器|每组 CRITICAL / NO_COMMON_RUNNER，含该组的方案不可计算|

## JSON 输出

- title、policy、disclaimer 为标题、拟议标记和复核声明。max_excluded 为上限。所有数值输出为去掉末尾无效小数零的十进制字符串。
- groups 为排程优先顺序的数组，每项含 group、tests（用例标识数组）、compatible（交集标识数组）、
  repeat_minutes（重跑分钟）、minutes（含重跑分钟）。
- before、after 为隔离前后方案，各含 completion_minutes、fee、assignments（按分配顺序的数组，
  每项含 group、runner、start、end，起止单位为分钟）。不可计算的方案为 null。
- savings 含 completion_minutes、fee，任一方案不可计算则为 null。
- excluded 为排除明细数组，每项含 test、group、reason（requested 为直接提议，linked 为同组连带）。
- alerts 为告警数组，每项含 level、code（见边界表）和 message（中文说明）。

## Markdown 输出

报告包括风险提示、方案对比、排除覆盖、分组估算及隔离前后排程。用例、组和执行器标识符逐个使用行内代码格式，
包括风险提示中的组标识，便于区分 `__T__` 和 `T`。JSON 中保留标识符原值。

## 适用范围

仅使用离线汇总数据，不自动判定不稳定性，不执行测试。未考虑启动、排队、空闲计费和隔离队列运行成本。
贪心排程不保证全局最优，排除清单仅反映用例级覆盖变化。

## 资源索引

- `engine.py` 提供离线命令行与脱敏演示。
- `test_engine.py` 使用标准库在同一进程内验证计算、命令行输出和退出码，不启动子进程。
