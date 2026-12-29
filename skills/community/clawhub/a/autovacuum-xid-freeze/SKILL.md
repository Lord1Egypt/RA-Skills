---
name: autovacuum-xid-freeze
display_name: "数据库事务回卷与冻结预警"
version: "1.0.0"
description: "Rank offline table snapshots by freeze runway minus maintenance time and check dead tuple triggers."
description_zh: "根据离线表快照估算清理触发线与冻结维护余量，提示速率缺失和超限风险。"
---
# 数据库事务回卷与冻结预警

适用于巡检、维护排期和冻结预警复核。所有规则与阈值均为拟议 / PENDING_POLICY_PARAM。
仅作离线辅助工具，不构成最终审计结论，须由数据库专业人员复核。

## 使用示例

在技能目录下使用 Python 3.10+，将下方 JSON 保存为 `snapshot.json`。

```bash
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "tables": [
    {
      "table_id": "sample_a",
      "live_tuples": 10000,
      "dead_tuples": 1051,
      "vacuum_threshold": 50,
      "vacuum_scale_factor": "0.1",
      "xid_age": 199700000,
      "freeze_limit": 200000000,
      "maintenance_hours": "1.5",
      "xid_per_hour": 100000
    }
  ]
}
```

示例触发线 1050，剩余 300000 XID，可用 3 小时，余量 1.5 小时，仅报 VACUUM_DUE，等级 WARNING，退出 0。
演示包含三种等级，严格模式退出 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0，指定 `--strict-exit` 且出现 CRITICAL 时退出 2。输入或参数错误退出 1，错误写入标准错误。

## 输入结构

UTF-8 JSON 对象仅含非空数组 `tables`。每项为下表对象，除速率外全部必填。拒绝重复键、多余字段及 null。

|字段|含义与范围|
|---|---|
|table_id|唯一脱敏标识，区分大小写，1 至 64 位。首位为 ASCII 字母、数字、下划线或汉字 U+4E00 至 U+9FFF，后续还可用点和短横线|
|live_tuples / dead_tuples|估计活元组数 / 死元组数，非负整数，独立统计|
|vacuum_threshold|表级基础触发数，非负整数|
|vacuum_scale_factor|非负乘数，例如 0.1 表示 10%|
|xid_age|当前冻结年龄，整数 0 至 2147483647|
|freeze_limit|配置的冻结年龄限值，整数 1 至 2147483647|
|maintenance_hours|非负预计维护小时数|
|xid_per_hour|可选，非负历史平均 XID 消耗量每小时，使用该表所在环境的观测值|

数值为 JSON 数字或同格式字符串，最大 999999999999999999，最多 12 位小数。整数允许全零小数部分。
负零归零，拒绝布尔值、指数、非有限值、前导加号、多余前导零及空白。只接收单次快照和已计算速率，不解析时间序列。

## 拟议规则与边界

|条件|结果|
|---|---|
|死元组数 > 基础触发数 + 活元组数 × 乘数|WARNING，VACUUM_DUE。小于或等于不触发|
|年龄 ≥ 限值|CRITICAL，FREEZE_LIMIT。剩余 XID 与剩余小时均为 0|
|年龄 < 限值且速率为正|剩余 XID = 限值 − 年龄，剩余小时 = 剩余 XID ÷ 速率|
|未到限且剩余小时 ≤ 维护小时|CRITICAL，NO_SLACK。大于时无此告警|
|速率省略 / 为零|WARNING，MISSING_RATE / ZERO_RATE。未到限时剩余小时与余量未知，剩余 XID 仍可计算|

余量 = 剩余小时 − 维护小时。按未显示舍入的余量升序，未知置后，同值按标识 Unicode 升序。
各提示可并存，表级和总体均取最高等级 CRITICAL > WARNING > OK。无提示为 OK。

## 输出结构

JSON 根对象含 `title`、`policy`、`disclaimer`、`level` 四个字符串及排序后的 `tables` 数组。
每项回显全部输入字段，缺失的 `xid_per_hour` 输出 null，并增加以下字段。

|字段|类型和含义|
|---|---|
|vacuum_trigger / vacuum_due|精确触发线字符串 / 是否超过触发线的布尔值|
|remaining_xids|剩余 XID 数量字符串，最低为 0|
|runway_hours / slack_hours|剩余小时 / 维护余量字符串，未知为 null|
|level / alerts|等级字符串 / 上表告警码字符串数组，无提示为空数组|

所有数值均以普通十进制字符串输出，去除无意义末尾零。仅两项估算小时按 ROUND_HALF_UP 保留至多两位小数，判级在舍入前进行。
Markdown 输出中文汇总、排序表及提示，未知值标为“未知”。

## 局限与资源索引

恒速外推未计入排队、锁等待、负载变化或其他清理机制。简化触发线不保证实际调度，配置限值不代表真实回卷时刻。
不连接数据库，不执行维护。仅依赖标准库。

- `engine.py` 提供命令行、演示与报告。
- `test_engine.py` 提供边界、输入及命令行回归测试。
