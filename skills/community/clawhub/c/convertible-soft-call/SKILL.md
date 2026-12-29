---
name: convertible-soft-call
display_name: "可转债强赎窗口复核"
version: "1.0.0"
description: "Review session closes against effective conversion prices and find the first qualifying full rolling window."
description_zh: "依据给定交易日历和转股价调整记录复核每日命中及首个达标完整窗口。"
---
# 可转债强赎窗口复核

仅供辅助复核，非最终审计结论，不构成强赎决定或投资建议。
所有阈值均标记为 **拟议 / PENDING_POLICY_PARAM**，不预设具体债券条款。
由使用者核实日历、停牌处理、生效日及条款。程序不联网，不推断日历外遗漏或实际赎回行为。

## 使用示例

在技能目录使用 Python 3.10+。必选 --demo 或 --input 二者之一。
--format 可选 json 或 md（默认 md），--strict-exit 可选，-h 或 --help 显示帮助。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --input - --format md < case.json
```

以下为 case.json 内容。最后一条命令使用支持输入重定向的 shell，路径 - 读取标准输入。

```json
{
  "calendar": ["2025-03-03", "2025-03-04", "2025-03-05"],
  "sessions": [
    {"date": "2025-03-03", "close": 12},
    {"date": "2025-03-04", "close": "13"},
    {"date": "2025-03-05", "close": "11.70"}
  ],
  "resets": [
    {"date": "2025-03-03", "price": 10},
    {"date": "2025-03-05", "price": 9}
  ],
  "multiplier": "1.3",
  "window": 3,
  "required_hits": 2
}
```

示例逐日命中为否、是、是，首个达标窗口从 2025-03-03 至 2025-03-05，命中 2 次，无预警。
内置演示另含缺失收盘价，严格模式返回 2。

## 输入约束

UTF-8 JSON 对象，可带 BOM。示例列出全部字段，各层字段必填，拒绝额外或重复键。
三个数组各最多 100000 条，各自按真实日期 YYYY-MM-DD 严格递增，日期作为唯一标识。

|字段|含义与约束|
|---|---|
|calendar|非空应有交易日数组，允许自然日间隔|
|sessions|日历内的 date、close 对象数组，可为空。收盘价非负，null 或整条缺失表示缺报|
|resets|非空 date、price 对象数组，正转股价从该日收盘前生效。首条不晚于首个交易日，末条不晚于最后交易日|
|multiplier|正倍数，直接相乘|
|window、required_hits|窗口长度、最低命中次数，均为正整数，可写等值小数|

数字或同格式字符串限普通十进制，整数部分 1 至 30 位，除单个 0 外无前导零，
可附 1 至 18 位小数。负零按零处理。拒绝布尔值、指数、非有限数、空白和控制字符。

## 判定边界

|条件|处理|
|---|---|
|调整日早于或等于交易日|采用最近生效价，跨调整保留历史命中，未来调整不回溯|
|收盘价低于、等于、高于转股价乘倍数|分别为未命中、命中、命中。按精确值判断|
|连续有效记录不足窗口|累计已有命中，不判达标。全程没有完整窗口发 WARNING / NO_FULL_WINDOW|
|记录数达到或超过窗口|只保留最近 window 个交易日。命中数小于要求不达标，等于或超过即达标|
|缺报|CRITICAL / MISSING_SESSION，清空滚动记录，从下个有效日重新累计|
|required_hits 大于 window|CRITICAL / HITS_ABOVE_WINDOW，保留明细，无达标窗口|

达标本身不触发预警。成功默认返回 0，严格模式存在 CRITICAL 返回 2，仅 WARNING 或无预警返回 0。
参数错误、文件读取失败或输入无效返回 1，错误写入标准错误。

## 输出

JSON 根对象字段如下。Markdown 展示参数、首个可验证的达标完整窗口、风险提示和逐日明细。

- skill_id 固定为 423_convertible_soft_call，policy 为拟议标记，disclaimer 为辅助复核声明。
- multiplier 为十进制字符串，window、required_hits 为整数。
- first_qualifying_window 为结束日最早的达标完整窗口，含 start、end 日期和整数 hits，无则为 null。
- rows 按日历逐日输出 date、effective_date（所用转股价生效日）、conversion_price、threshold、close、
  hit（当日命中）、rolling_hits（滚动命中整数）、full（完整）、qualifies（达标）。
  三个价格字段以 ROUND_HALF_UP 显示四位小数字符串。hit、full、qualifies 为布尔值。
  缺报时 close、hit、rolling_hits 为 null，full 和 qualifies 为 false。
- alerts 为预警数组，每条含 level、code、message 三个字符串，无预警为空数组。

## 资源索引

- engine.py 提供离线 CLI、内置演示和两种报告。
- test_engine.py 提供标准库 unittest 验证。
