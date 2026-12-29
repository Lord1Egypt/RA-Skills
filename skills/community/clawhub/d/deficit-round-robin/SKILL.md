---
name: deficit-round-robin
display_name: "多租户赤字轮询与带宽份额回放"
version: "1.0.0"
description: "Replay FIFO byte scheduling with carried deficits and compare delivered and configured shares."
description_zh: "按字节额度回放多租户赤字轮询，核对发送顺序、截止份额和剩余积压。"
---
# 多租户赤字轮询与带宽份额回放

适用于离线复核固定队列快照。仅供调度回放辅助分析，不构成最终审计结论或带宽承诺。
所有场景参数和告警规则均为**拟议 / PENDING_POLICY_PARAM**，没有默认积压红线。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input scenario.json --format json --strict-exit
```

将下例保存为 UTF-8 的 `scenario.json`。可带 BOM。

```json
{
  "round_limit": 2,
  "max_backlog_bytes": 1000,
  "queues": [
    {"id": "B", "quantum": 500, "packets": [800, 900, 100]},
    {"id": "A", "quantum": 1000, "packets": [600, 400, 700]}
  ]
}
```

第 1 轮 A 发送 600、400，B 累计 500。第 2 轮 A 发完 700 并清零，B 发送 800 后剩余额度 200。
共发送 2500 字节，A、B 实发份额分别为 68% 和 32%。B 积压 1000 字节，恰等于上限，返回 WARNING 和退出码 0。
内置演示把上限改为 600，触发 CRITICAL，第一条命令返回 2，第二条返回 0。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 使 CRITICAL 返回 2。其余有效回放返回 0。参数、文件或输入无效时返回 1，错误写入标准错误。
`-h` 或 `--help` 查看帮助。

## 输入约定

根对象和队列对象只允许下表字段，拒绝重复键。除注明可选外均必填。

|字段|类型与约束|
|---|---|
|round_limit|非负整数，0 表示初始快照|
|max_backlog_bytes|可选非负整数，总积压字节上限，省略则不检查超限|
|queues|非空对象数组|
|queues[].id|唯一非空字符串，区分大小写，无首尾空白、C0、DEL、C1、Zl、Zp 和孤立代理码点|
|queues[].quantum|正整数，每轮新增字节额度|
|queues[].packets|按 FIFO 排列的正整数字节数数组，可为空|

整数接受 JSON 数字或十进制字符串，可有负号和全零小数部分，整数有效位最多 30 位。
负零归零后仍须满足范围。拒绝布尔值、指数、非有限数、空白及非 ASCII 数字。无时间戳或到达区间输入。

## 规则与边界

从第 1 轮开始按 ID 的 Unicode 码点升序访问非空队列。初始余额为零。
每轮把额度加到结余额度上，连续扣减可发的完整队首包。达到轮限或全部发完即停止。
实现会跳过只有额度累积的访问，截止时补足这些轮次的余额。

|条件|动作|
|---|---|
|队首大小 < 余额|发送并继续检查下一包|
|队首大小 = 余额|发送，余额归零|
|队首大小 > 余额|保留余额，后包不可越过队首|
|队列清空|立即丢弃余量，后续不再累计|
|总发送为 0|所有份额与偏差均为 null|
|总积压为 0|无告警|
|总积压为正且未设置上限，或低于、等于上限|WARNING / BACKLOG|
|总积压 > 已设置上限|CRITICAL / BACKLOG_LIMIT|

实发份额按各队列发送字节占总发送字节计算。额度基准包含所有配置队列，包括初始为空或提前清空的队列。
偏差为实发百分比减额度百分比，按未舍入值计算。各项独立用 Decimal、ROUND_HALF_UP 保留四位小数，零统一显示为 0。
短窗口、包长和空队列都可能造成偏差。偏差本身不触发告警。模型不模拟新到达、链路速率、时延或丢包。

## 输出约定

JSON 根对象如下。所有数值均为普通十进制字符串，整数无小数部分。Markdown 展示相同结果，以破折号表示空项。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助用途声明|
|round_limit、max_backlog_bytes|输入轮限、总积压上限，未设置上限时后者为 null|
|rounds、served_bytes、backlog_bytes|实际轮数、总发送字节、总积压字节|
|queues|按 ID 升序排列的队列结果数组|
|queues[].id、quantum、served_bytes、deficit|队列标识、额度、已发字节、截止剩余额度|
|queues[].backlog_bytes、backlog|积压字节数、按 FIFO 排列的剩余包大小数组|
|queues[].served_pct、quantum_pct、gap_pp|实发百分比、额度百分比、偏差百分点，空闲时均为 null|
|events|按轮次和 ID 排列的发送记录数组，省略未发包的访问|
|events[].round、id、packets、deficit|轮次、队列、此次发包大小数组、此次访问结束时余额|
|alerts|告警对象数组，无告警时为空数组|
|alerts[].level、code、message|级别、规则代码、中文提示|

## 资源索引

- `engine.py` 提供校验、调度、份额计算和报告。
- `test_engine.py` 提供边界、逐轮对照与命令行测试。
- `SKILL.md` 提供输入输出约定与示例。
