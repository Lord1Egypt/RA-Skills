---
name: queue-service-variance
display_name: "单服务台长尾等待成本"
version: "1.0.0"
description: "Estimate M/G/1 queue costs and compare with constant service at the same mean."
description_zh: "按泊松到达率、离散服务时长和等待单价测算排队成本及方差溢价。"
---
# 单服务台长尾等待成本

适用于单窗口排队评估、服务标准化收益估算。仅供辅助测算，不作为最终审计结论。
未确认的业务限值均为拟议 / PENDING_POLICY_PARAM。工具未预设业务告警限值。

## 使用示例

在本目录下运行，Python 3.10+，仅用标准库。将以下内容保存到自选输入路径（示例为 input.json）。

```json
{
  "scenarios": [
    {
      "id": "常态",
      "arrivals_per_hour": 3,
      "cost_per_customer_hour": "40",
      "service": [
        {"hours": 0.1, "probability": "0.9"},
        {"hours": "1.1", "probability": 0.1}
      ]
    }
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例文件返回 0。利用率 0.6，平均等待 0.4875 小时，平均排队 1.4625 人，
每小时成本 58.5 元，其中定长基准 18 元，方差溢价 40.5 元。
演示另含满载和超载，以上两条演示命令分别返回 2 和 0。

--demo 与 --input 路径必选其一。--format 可选 json 或 md（默认）。
--strict-exit 使任一 CRITICAL 返回 2，其余有效输入返回 0。
输入或参数错误始终返回 1，错误写入标准错误流。-h 或 --help 显示帮助。

## 输入 JSON

UTF-8，可带 BOM。所有字段必填，拒绝多余或重复键。
根对象仅有 scenarios（非空场景对象数组）。每个场景包含以下字段。

|字段|约束|
|---|---|
|id|唯一、区分大小写，1–64 位 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|arrivals_per_hour|λ，每小时平均到达人数，非负|
|cost_per_customer_hour|c，每人每小时等待成本（元），非负|
|service|非空数组，各项仅含 hours（非负小时数）和 probability（0 至 1，含端点）|

数值可用 JSON 数字或普通十进制字符串，整数部分必填，小数点后须有数字，
整数和小数部分各最多 60 位 ASCII 数字。允许负零，拒绝布尔值、空白、
正号、指数和非有限值。相同时长可分项列出，所有概率之和必须精确等于 1。

## 输出与边界

JSON 根对象含 title（标题）、policy（拟议标记）、disclaimer（辅助声明）和
results（按输入顺序排列的结果数组）。结果含 id、status 和下表各字段。
数值输出为去除小数末尾零的普通十进制字符串，负零归零。

|字段|定义|
|---|---|
|m|Σ p·h，平均服务时长（小时）|
|s|Σ p·h²，二阶原点矩（小时²）|
|variance|s − m²，服务时长方差（小时²）|
|utilization|u = λm|
|wait_hours|W = λs / [2(1−u)]，平均排队等待小时数|
|queue_length|L = λW，平均排队人数，不含在服人员|
|cost_per_hour|cL，每小时等待成本（元）|
|constant_wait_hours|W₀ = λm² / [2(1−u)]，同均值定长服务等待小时数|
|constant_cost_per_hour|cλW₀，定长基准每小时等待成本（元）|
|variance_premium_per_hour|cλ²(s−m²) / [2(1−u)]，每小时方差溢价（元）|

|数学边界|status 与处理|
|---|---|
|u < 1|OK，计算全部指标，零到达时等待和成本均为零|
|u = 1|CRITICAL，满载，从 wait_hours 起的六项均为 null|
|u > 1|CRITICAL，超载，同样停止计算六项|

前四项精确输出。等待时间和人数最多保留 8 位小数，金额最多 2 位，
按 ROUND_HALF_UP 分别舍入，显示金额相减可能与直接计算的溢价有分位差异。
假设单台先到先服务、泊松到达、服务时长独立同分布且与到达独立，
无弃排或容量限制。仅估算稳态均值，不预测分位数、瞬时拥堵或实际业绩。

## 资源索引

- `engine.py` 命令行、内置演示及报告生成。
- `test_engine.py` 单元测试及命令行回归验证。
