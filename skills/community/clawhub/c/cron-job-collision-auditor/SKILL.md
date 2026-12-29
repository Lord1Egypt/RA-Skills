---
name: cron-job-collision-auditor
display_name: "分布式 Cron / 批处理调度窗口重叠检测、峰值资源争抢与超时追赶雪崩审计器"
version: "1.0.0"
description: "Expand numeric five-field cron schedules and audit reentry, capacity, dependencies and outage replay offline."
description_zh: "用于批处理、ETL、运维排程上线前检查，定位整点超额、保护窗口占用、依赖倒置及停机补跑风险。"
---
# 分布式 Cron / 批处理调度窗口重叠检测、峰值资源争抢与超时追赶雪崩审计器

所有策略、阈值、默认行为和示例参数均为 **拟议 / PENDING_POLICY_PARAM**。
仅作调度规划辅助工具，模拟结果不代表实际运行记录或最终审计结论。

## 使用示例

Python 3.10+，仅标准库。从仓库根目录运行，将下方 JSON 保存为 input.json。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一，`--format json|md` 默认 md。
有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，只有 WARNING 或无告警仍退出 0。
无效参数或输入退出 1，错误写入标准错误。演示严格模式退出 2。

```json
{
  "start_date": "2026-01-05",
  "horizon": "24h",
  "quota": {"cpu": 2, "ram_gib": 4, "db_slots": 2},
  "jobs": [
    {"id": "batch", "cron": "*/15 0 * * *", "expected_duration_min": 10,
     "demand": {"cpu": "0.8", "ram_gib": 1, "db_slots": 1}}
  ],
  "outage": {"start_min": 0, "end_min": 45}
}
```

示例在第 0、15、30、45 分钟触发。漏调 3 次，积压 30 任务分钟，恢复时叠加正常触发共 4 个实例，
CPU 峰值 3.2 核。出现 QUOTA 和 CATCH_UP，严格模式退出 2。

## 输入约定

UTF-8 JSON 对象，禁止重复键、额外字段及空值。数值可用 JSON 数字或普通十进制字符串
（整数部分 1 至 10 位，可带负号），小数最多 6 位，布尔值不能代替数字。零统一输出为 0。

|字段|含义|
|---|---|
|start_date|YYYY-MM-DD，自当日零点开始，日期须能容纳审计期和后续 7 天|
|horizon|字符串 24h 或 7d，分别为 1440 或 10080 分钟|
|quota|单个共享资源池的正配额|
|jobs|1 至 100 个任务对象|
|blackouts|可选，默认 []，至多 100 个业务高峰或维护保护窗口，取并集|
|outage|可选，单个调度暂停窗口，缺省不模拟恢复|

窗口统一为 `{"start_min":0,"end_min":60}` 形式，相对起点的整数分钟，0 ≤ 起点 < 终点 ≤ 总分钟数，左闭右开。
quota 和 demand 均含 cpu（核）、ram_gib（GiB）、db_slots（整数连接槽），各项上限 1000000000，demand 可为零。

|任务字段|含义|
|---|---|
|id|唯一脱敏标识，ASCII 字母开头，其后为 ASCII 字母、数字、下划线或短横线，最长 48 字符|
|cron|最长 512 字符，五段以空格或制表符分隔|
|expected_duration_min|整数 1 至 10080 分钟|
|demand|单实例恒定需求|
|locked|可选布尔值，默认 false，true 表示单实例锁|
|depends_on|可选上游 id 数组，默认 []，最多 100 个，禁止重复、未知引用和环|

五段依次为分 0–59、时 0–23、月日 1–31、月 1–12、星期 0–7（0 和 7 都是周日）。
每段支持逗号并集去重、整数、星号、闭区间 a-b，星号或区间可加 /n，从下界起步。
数字限 1 至 2 位 ASCII 数字，步长 1 至该段取值个数，禁止倒序、名称、宏、注释和命令。
月日或星期有一段以星号开头时取交集，否则取并集。仅匹配真实公历日期。

## 判定边界

|代码|规则|
|---|---|
|SELF_OVERLAP|无锁且耗时 ≥ 最短间隔即 CRITICAL，等号按风险处理。实际占用到结束前一分钟|
|QUOTA|任一资源需求 > 配额为 CRITICAL，等于配额通过|
|HOUR_PEAK|整点分钟同时运行至少两个实例且超额，追加 CRITICAL|
|BLACKOUT|任一执行分钟落入保护窗口即 CRITICAL，恰好结束或在窗口终点启动通过|
|INVERSION|常规实际启动早于直接上游预计完成即 CRITICAL，等于或晚于通过|
|NO_PARENT|找不到可配对上游时 WARNING，每条依赖至多一次|
|CATCH_UP|有漏调即 WARNING，恢复负载仍按相同配额和保护窗口判定|

最短间隔使用期内触发点，并额外寻找期后 7 天内首个触发点作为末次间隔的终点。
不引入期前实例。常规有锁任务忙时跳过。逐条依赖优先匹配当日不晚于子任务的最近启动，
其次当日首轮，再其次最近历史启动。每条边只报首次倒置，不自动推迟下游。
暂停期间已启动任务继续，每次漏调均补跑。无锁在恢复时同时启动，有锁从恢复且空闲时起串行补跑，
补跑优先于正常调度。负载仅统计期内，期末未启动的补跑计入 pending。
无夏令时、跨时区、执行失败、资源限流排队或历史状态推断。依赖配对需按实际批次复核。

## 输出 JSON

- 顶层 title、policy、disclaimer 为文本，start_date、horizon、quota 对应输入。
  时间偏移为 JSON 整数，其他数值为定点十进制字符串。Decimal 使用 ROUND_HALF_UP，比较前不舍入。
- calendar 按 id 索引，每项含 fire_minutes（全部计划分钟数组）、min_interval_min（无可比较间隔为 null）、
  expected_duration_min、locked。
- baseline 为常规场景，recovery 为恢复场景（未配置时为 null）。场景含 jobs、missed（总漏调）、
  backlog_min（漏调次数乘耗时后求和）、pending、peak、curve。
- 场景 jobs 按 id 索引，含 started（期内启动含补跑）、skipped（锁跳过）、missed、pending。
  peak 含 concurrency（并发实例）、cpu、ram_gib、db_slots 各自最大值。
- curve 为覆盖全期的连续区间数组，相邻相同状态合并。每项含 start_min、end_min、与 peak 同名的四项负载、
  over（超额资源名数组）、blackout（是否发生保护冲突）。
- alerts 数组每项含 level、code、message。场景负载类告警各报首次，完整区间见 curve。
  Markdown 汇总触发计划、峰值、任务计数和冲突区间。

## 资源索引

- [engine.py](engine.py) 离线命令行引擎与演示数据
- [test_engine.py](test_engine.py) 边界、文档示例和 CLI 回归测试
