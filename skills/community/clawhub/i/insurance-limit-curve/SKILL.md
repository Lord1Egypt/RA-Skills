---
name: insurance-limit-curve
display_name: "赔偿限额提升因子测算"
version: "1.0.0"
description: "Integrate a piecewise linear survival curve and reprice a higher insurance limit."
description_zh: "对损失生存曲线进行分段线性插值和梯形积分，测算限额提升因子与重算保费。"
---
# 赔偿限额提升因子测算

适用于已有同口径损失生存曲线、基准保费及两个限额的提额试算。金额单位均为元。
仅作辅助测算，不构成最终审核、承保决定或正式报价。输入参数及保费上限均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录下使用 Python 3.10+，仅依赖标准库。将下方 JSON 保存为 UTF-8 文件 input.json。

```json
{
  "base_premium": 6000,
  "base_limit": 50000,
  "requested_limit": 150000,
  "premium_cap": 10000,
  "knots": [
    {"id": "A", "severity": 0, "survival": 1},
    {"id": "B", "severity": 100000, "survival": "0.4"},
    {"id": "C", "severity": 200000, "survival": "0.1"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
示例与演示数据相同，前两条命令返回 2，第三条返回 0。可用 `-h` 或 `--help` 查看帮助。

## 输入约束

仅 premium_cap 可省略。对象禁止重复键和额外字段。数值可用 JSON 数字或十进制字符串，
整数部分 1 至 30 位，可带 1 至 18 位小数，使用 ASCII 数字。拒绝负值、布尔值、空白、
非有限值、科学计数法和正号，负零归零后按字段约束校验。

|字段|规则|
|---|---|
|base_premium|基准保费，正数|
|base_limit|基准限额，正数|
|requested_limit|申请限额，基准限额至末节点金额，含两端|
|premium_cap|拟议保费上限，非负整分金额，无默认值|
|knots|至少两个节点组成的有序数组|
|knots[].id|唯一且区分大小写，1 至 64 个英文字母、数字、下划线或短横线|
|knots[].severity|损失金额，首点为零，随后严格递增|
|knots[].survival|生存概率，闭区间 [0,1] 内非递增，可持平|

## 计算与边界

对每个限额 L，在相邻节点 (x,p)、(y,q) 间取 S(L) = [p(y−L)+q(L−x)]/(y−x)。
从零到 L 逐段累加梯形面积 (右端−左端)×(两端生存概率之和)/2，末段截到 L，得到 LEV。
提升因子为申请 LEV 除以基准 LEV，重算保费为基准保费乘提升因子。计算使用 Decimal，
中间不使用展示值，最终按 ROUND_HALF_UP 舍入。

|条件|处理|
|---|---|
|申请限额低于基准、任一限额超过末点、曲线上升或基准 LEV 为零|输入无效，禁止外推|
|申请限额等于基准|因子为 1|
|上限缺省或重算保费按分舍入后低于上限|无预警|
|按分舍入后等于上限|WARNING，CAP_REACHED|
|按分舍入后超过上限|CRITICAL，CAP_EXCEEDED|

成功生成报告默认返回 0。启用 `--strict-exit` 时仅 CRITICAL 返回 2，无预警或仅 WARNING 返回 0。
参数、文件或输入错误向 stderr 输出错误信息，返回 1。

## JSON 输出

|字段|类型与示例结果|
|---|---|
|title、policy、disclaimer|字符串，技能标题、拟议标记和辅助测算声明|
|base_premium|十进制字符串，去除末尾小数零，示例为 "6000"|
|base、requested|两个对象，各含 limit（原限额去除末尾小数零）、survival（6 位小数）、lev（2 位小数），均为字符串|
|factor|6 位小数字符串 "2.029412"|
|repriced_premium|2 位小数字符串 "12176.47"|
|premium_cap|2 位小数字符串 "10000.00"，未设置为 null|
|alerts|数组，无预警为空，否则一个对象含 level、code、message 三个字符串，分别为级别、代码及中文说明|

示例基准与申请生存概率分别为 0.700000 和 0.250000，LEV 分别为 42500.00 和 86250.00。
示例触发 CRITICAL。模型假定其他定价条件不变，不估计曲线尾部、费用或免赔额影响。

## 资源索引

- `engine.py` 提供校验、测算和双格式报告。
- `test_engine.py` 包含边界、文档示例和命令行测试。
