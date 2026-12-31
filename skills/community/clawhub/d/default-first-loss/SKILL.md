---
name: default-first-loss
display_name: "首损分层损失分布测算"
version: "1.0.0"
description: "Convolve independent defaults and report expected tranche loss and exhaustion probability."
description_zh: "按独立违约概率与整数损失单位测算组合分布、预期分层损失及完全耗尽概率。"
---
# 首损分层损失分布测算

适用于同一期间、同一损失单位的脱敏组合压力测试。仅作辅助测算，不构成最终审计结论。
分层端点及预警规则均为**拟议 / PENDING_POLICY_PARAM**，须由使用方核实。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input portfolio.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
演示包含确定违约、零违约概率及不确定违约三项，首损层确定耗尽。
成功输出报告返回 0，加 `--strict-exit` 时仅 CRITICAL 返回 2。
输入、参数或读文件错误向标准错误流输出提示并返回 1。

示例 portfolio.json

```json
{
  "A": 2,
  "D": 6,
  "exposures": [
    {"id": "甲", "p": "0.25", "loss": 4},
    {"id": "乙", "p": 0.5, "loss": 6}
  ]
}
```

组合损失 0、4、6、10 的概率依次为 0.375、0.125、0.375、0.125。
预期分层损失为 2.25000000，完全耗尽概率为 0.50000000，等级 WARN，严格模式返回 0。

## JSON 输入

UTF-8（可带 BOM），最多 1 MiB。各对象仅允许下列必填字段，拒绝重复键。

|字段|约束|
|---|---|
|A、D|非负整数，A < D，A = 0 表示首损层|
|exposures|含 1 至 128 个对象的数组|
|exposures[].id|区分大小写的唯一字符串，1 至 128 字符，无首尾空白、C0、DEL、C1、Zl、Zp 或孤立代理码位|
|exposures[].p|违约概率，闭区间 [0,1]，最多 24 位小数|
|exposures[].loss|违约时损失的非负整数单位数|

数值接受普通十进制 JSON 数字或字符串，最多 64 字符，字符串格式为 `-?[0-9]+(?:\.[0-9]+)?`。
拒绝布尔值、指数、非有限数和空白。负零归零，整数允许全零小数部分，整数有效位最多 40 位。
为控制资源消耗，任一步非零概率组合损失档数超过 32768 即返回 1。

## 计算与边界

初始组合损失 0 的概率为 1。每项将原档 x 的质量 q 分配给 x 和 x + loss，
分别累加 q × (1 − p) 和 q × p。相同档合并，忽略零质量。

|组合损失 x|分层损失|完全耗尽|
|---|---:|---|
|x ≤ A|0|否|
|A < x < D|x − A|否|
|x ≥ D|D − A|是|

预期分层损失为各档概率乘分层损失之和。完全耗尽概率为 x ≥ D 的概率之和。
按未舍入耗尽概率分级，等于 0 为 OK，介于 0 与 1 之间为 WARN，等于 1 为 CRITICAL。
模型假定独立违约和固定违约损失，未建模相关性、回收波动或时间折现。

## JSON 输出

根对象除 distribution 外均为字符串。Markdown 展示相同测算结果。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助测算声明|
|A、D|规范化整数端点|
|distribution|按组合损失升序排列的对象数组|
|distribution[].loss、distribution[].tranche_loss|组合损失、分层损失，均为整数字符串|
|distribution[].probability|该档概率字符串|
|expected_tranche_loss|预期分层损失，单位与输入一致|
|exhaustion_probability|完全耗尽概率|
|level|OK、WARN 或 CRITICAL|

概率和期望仅在输出时按 ROUND_HALF_UP 保留八位小数。各档独立舍入，显示概率之和可能偏离 1，
极小概率可能显示为零，分级以未舍入值为准。

## 资源索引

- `engine.py` 提供校验、卷积和双格式命令行报告。
- `test_engine.py` 提供边界、示例与命令行回归测试。
