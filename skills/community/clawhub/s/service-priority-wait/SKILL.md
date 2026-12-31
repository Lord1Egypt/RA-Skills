---
name: service-priority-wait
display_name: "非抢占优先队列等待核算"
version: "1.0.0"
description: "Estimate mean queue waits by priority for a single nonpreemptive M/G/1 server."
description_zh: "按优先级测算单服务台各类平均排队时间，识别负载不稳定和拟议上限超限。"
---
# 非抢占优先队列等待核算

适用于分级派单、服务窗口容量评估。各类独立泊松到达，类内服务时间独立同分布且与到达独立。
单服务台有任务即服务，按固定优先级选下一件，类内先到先服务，正在服务的任务不中断。
仅供辅助测算，不构成最终审计结论或服务承诺。结果不含自身服务时间，不能推断分位数或逐单达标率。
所有等待上限均为拟议 / PENDING_POLICY_PARAM，无隐含默认上限。

## 使用示例

在仓库根目录用 Python 3.10+ 执行。将下方示例保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "classes": [
    {"id":"紧急工单","rate":0.2,"mean":1,"second_moment":2,"limit":"0.875"},
    {"id":"常规工单","rate":"0.2","mean":2,"second_moment":5,"limit":2.2}
  ]
}
```

示例总负载 0.6，残余工作量 0.7 分钟，等待分别为 0.875 和 2.1875 分钟，均未超限，退出 0。
内置演示上限依次为 1 和 2 分钟，常规工单超限。前两条命令分别退出 2 和 0。

- `--demo` 与 `--input <path.json>` 必选其一。支持 UTF-8 BOM。
- `--format json|md` 默认为 md。可用 `-h` 或 `--help` 查看帮助。
- 输入或参数无效时向标准错误输出提示并退出 1。有效报告默认退出 0。
  加 `--strict-exit` 后，有 CRITICAL 退出 2，否则退出 0。

## 输入约束

根对象仅有 classes，数组长度 1 至 1000，按优先级从高到低排列。每项仅含下表五个必填字段，禁止重复键。

|字段|含义|
|---|---|
|id|唯一非空字符串，区分大小写，禁止首尾空白、C0、DEL、C1、行及段分隔符和孤立代理码|
|rate|每分钟到达率 λ，零到达类按假设插入该类一件估算等待|
|mean|服务时间均值 m，分钟|
|second_moment|服务时间原点二阶矩 s，分钟²，包含均值平方|
|limit|拟议平均排队时间上限，分钟|

数值均为非负普通十进制 JSON 数字或字符串，整数与可选小数部分各 1 至 40 位 ASCII 数字。
允许负零并归零。拒绝布尔值、空白、指数、非有限值和显式正号。

## 计算与边界

各类负载 ρᵢ = λᵢmᵢ，总负载为各类负载之和。残余工作量 R = Σ(λᵢsᵢ) / 2。
A 为 1 减去更高优先级负载之和，B = A − ρᵢ。稳定时平均等待 W = R / (A × B)。

|条件|处理|
|---|---|
|s < m² 或 m = 0 且 s > 0|输入无效|
|s = m² 或 m > 0 且 s > m²|矩有效|
|总负载 ≥ 1|UNSTABLE_LOAD，全部 SKIPPED，跳过等待除法|
|总负载 < 1 且 R ≤ limit × A × B|OK，含等于上限|
|总负载 < 1 且 R > limit × A × B|EXCEEDED，触发 WAIT_EXCEEDED|

使用 Decimal，等待按 ROUND_HALF_UP 显示至多六位小数，按未舍入值判定。

## JSON 输出

数值均为普通十进制字符串，去掉多余小数尾零。

- title 为技能标题，policy 为所有 limit 的拟议标记，disclaimer 为辅助声明。
- stable 为稳定性布尔值，total_load 为总负载，residual 为 R（分钟）。
- classes 按原序返回 id、rate、mean、second_moment、limit 及 load（ρᵢ）、
  spare_before（A）、spare_through（B）、wait（分钟，暂停时为 null）、status（见边界表）。
- alerts 为告警数组，无告警时为空。每项含 level（CRITICAL）、code（见边界表）和
  id（超限类别标识，系统不稳定时为 null）。

## 资源索引

- `engine.py` 为独立命令行引擎。
- `test_engine.py` 为标准库单元及命令行测试。
