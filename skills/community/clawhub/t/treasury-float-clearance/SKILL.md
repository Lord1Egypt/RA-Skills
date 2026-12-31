---
name: treasury-float-clearance
display_name: "收款清算浮款损失归因"
version: "1.0.0"
description: "Split receipt float into deposit and clearing delays and reconcile daily funding costs."
description_zh: "按自然日拆分收款至存入、存入至可用的占资成本，核对总额并提示延迟。"
---
# 收款清算浮款损失归因

适用于收款到账复盘、清算延迟排查和日资金成本核对。仅供资金成本归因辅助分析，不构成最终审计结论。

## 使用示例

在技能目录运行，示例输入保存为 UTF-8 文件 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

```json
{
  "delay_limit_days": 2,
  "daily_rates": {"2026-04-01": "0.0002", "2026-04-02": "0.0003"},
  "receipts": [
    {"id": "R-01", "amount": "25000", "receipt_date": "2026-04-01",
     "deposit_date": "2026-04-02", "availability_date": "2026-04-03"}
  ]
}
```

示例两段各 1 天，存入成本 5.00 元，清算成本 7.50 元，总成本 12.50 元，尾差 0.00 元，状态 WARNING，退出码 0。

--demo 与 --input 路径必选其一。--format 可选 json 或 md，默认 md。-h 或 --help 显示帮助。演示覆盖三种状态。

|运行结果|默认退出码|加 --strict-exit 的退出码|
|---|---|---|
|报告仅含 OK 或 WARNING|0|0|
|报告含任一 CRITICAL|0|2|
|逐笔或汇总的未舍入成本核对冲突|1|2|
|输入、文件读取或参数错误|1|1|

核对冲突和输入、文件读取或参数错误仅向标准错误写入诊断，不输出报告。

## JSON 输入

仅接受下列字段，禁止重复键。字段名和字符串值禁止 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的控制字符。日期严格为 YYYY-MM-DD。

金额、日利率和延迟阈值可用普通 JSON 数字或十进制字符串。按原文检查，整数部分为 1 至 30 位，若有小数点则小数部分为 1 至 18 位，均限 ASCII 数字。字符串允许前导零，前导零和小数末尾的零均计入各自位数。裸数字须符合 JSON 语法。数值须非负，允许负零并按零处理，负号不计位数。拒绝布尔值、指数写法（含裸数字和字符串）、非有限数、前置加号和数值字符串中的空白。

|字段|要求|
|---|---|
|receipts|必填非空数组，逐笔对象含以下五个必填字段|
|id|区分大小写且唯一，1 至 64 个 ASCII 字母、ASCII 数字、基本汉字（U+4E00 至 U+9FFF）、点、下划线或连字符。JSON 原样保留，Markdown 用行内代码显示，保留下划线|
|amount|收款金额，元，允许零|
|receipt_date / deposit_date / availability_date|依次为收款、存入、可用日期，须非递减|
|daily_rates|必填对象，日期键对应日资金利率，0.0002 表示每日 0.02%。所有占资日必须覆盖，允许额外有效日期，无占资日可为空对象|
|delay_limit_days|可选整数天，小数部分若存在须全为零，默认 2，默认及自定义均为拟议 / PENDING_POLICY_PARAM|

## 规则与边界

存入段为 [收款日, 存入日)，清算段为 [存入日, 可用日)。同日交接为零天，周末照计。各段逐日累加金额乘当日利率，全区间另按金额乘日利率之和复核。逐笔及汇总都先核对精确值，再以 ROUND_HALF_UP 输出成本到分。汇总直接累加原值，可能与展示行之和有分差。不复利、不折算年率、不推断缺失利率或实际赔偿。

|总天数与拟议阈值比较|status|严格模式下该笔触发的退出码|
|---|---|---|
|小于|OK|0|
|等于|WARNING|0|
|大于|CRITICAL|2|

## JSON 输出

- title、policy、disclaimer 均为字符串，分别为标题、拟议 / PENDING_POLICY_PARAM、辅助工具声明。delay_limit_days 为生效整数天。
- receipts 数组按输入顺序保留五个逐笔字段，amount 为去除多余整数前导零和小数尾零的普通十进制字符串，零统一为 "0"。增加整数 deposit_days、clearing_days、total_days 和字符串 status，以及以下核对字段。
- summary 对象只含同样的五个核对字段。

|核对字段|含义|
|---|---|
|deposit_cost / clearing_cost / total_cost|存入、清算、全区间成本，均为两位小数字符串（元）|
|rounding_delta|展示总成本减两段展示成本之和，两位小数字符串（元），可为负|
|reconciled|布尔值，报告中恒为 true。未舍入成本核对冲突时不生成报告，退出码见上表|

## 资源索引

- engine.py 提供离线计算、演示和中文 Markdown 报告。
- test_engine.py 提供标准库单元测试，在同一进程内调用命令行入口。
