---
name: publisher-makegood-inventory
display_name: "保量广告补投库存与赔付核算"
version: "1.0.0"
description: "Allocate dedicated slots in ID order and price uncovered views at the supplied CPM."
description_zh: "按广告位 ID 顺序分配专属库存，核算超额抵扣与剩余曝光赔付。"
---
# 保量广告补投库存与赔付核算

适用于保量广告对账、补投排期前复核和赔付测算。仅供辅助测算，不构成最终审计结论或赔付决定。
所有未确认参数及分级口径均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

Python 3.10+，在技能目录运行。将下方 JSON 保存为 input.json。

```json
{
  "guaranteed_views": 10000,
  "valid_views": 7500,
  "credit_per_slot": 1000,
  "slot_ids": ["位-B", "位-A"],
  "refund_cpm": "12.50"
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

首例缺口 2500 次，需要 3 位，按位-A、位-B 顺序使用 2 位，抵扣 2000 次，超额 0 次，余 500 次，赔付 6.25 元，返回 2。
演示依次包含足额、超额和库存不足三笔，未启用严格退出时返回 0。

- 必选且互斥的来源为 `--demo` 和 `--input <path.json>`。支持 UTF-8 及 UTF-8 BOM。
- `--format json|md` 默认 md。帮助选项为 `-h` 或 `--help`。
- 输入有效时返回 0，启用 `--strict-exit` 且任一订单为 CRITICAL 时返回 2。
- 参数、文件或数据无效时返回 1，错误写入标准错误，整批不出报告。

## 输入

顶层为一笔订单对象或非空订单数组。每笔恰含以下字段，拒绝重复键。
数值可用 JSON 数字或普通十进制字符串。字符串使用 ASCII 数字，允许前导零，若有小数点则两侧都须有数字。
数值字段拒绝布尔值、指数写法（包括 JSON 数字和字符串）、非有限值、字符串内空白和正号。负零归零。

|字段|约束|
|---|---|
|guaranteed_views|保量次数，非负整数|
|valid_views|有效次数，非负整数，可超过保量|
|credit_per_slot|每位统一抵扣次数，正整数|
|slot_ids|专属广告位字符串数组，允许空数组|
|refund_cpm|每千次赔付单价，非负十进制数，单位元|

整数可带全零小数部分。整数输入和两种报告的整数输出均不受 Python 的整数转十进制字符串位数设置影响，
超过 4300 位也保留全部数字。实际规模受可用内存和 Decimal 运算范围限制。

ID 非空，无首尾空白、C0、DEL、C1、行分隔符、段分隔符或孤立代理码点。
按 Unicode 码点区分大小写并升序分配，A10 在 A2 前。同次输入中任意重复或共享 ID 均拒绝，包括未用库存。

## 规则与输出

缺口 = max(保量 − 有效, 0)。所需位数 = 缺口除以每位抵扣次数后向上取整。
使用位数取所需与可用的较小值。总抵扣 = 使用位数 × 每位抵扣次数。
余缺 = max(缺口 − 总抵扣, 0)，超额 = max(总抵扣 − 缺口, 0)。
赔付 = 余缺 × CPM ÷ 1000，使用 Decimal，仅最终金额按 ROUND_HALF_UP 保留两位。

|总抵扣与缺口|status|严格退出码（单笔）|
|---|---|---|
|小于|CRITICAL，即使赔付舍入为零|2|
|等于|OK，含无缺口|0|
|大于|WARNING，超额不结转|0|

JSON 顶层含 policy（拟议标记）、disclaimer（辅助声明）和 results（按输入顺序的订单结果数组）。
每个结果包含以下字段，次数和位数均为无引号、无指数的 JSON 整数。
下游用 Python 读取超长整数时，可使用 `json.loads(text, parse_int=decimal.Decimal)` 避免默认整数解析器的位数限制。

|字段|含义|
|---|---|
|guaranteed_views、valid_views、credit_per_slot|输入次数|
|refund_cpm|单价十进制字符串|
|gap_views、credited_views、remaining_views、excess_views|缺口、总抵扣、余缺、超额次数|
|available_slots、needed_slots、used_slots|可用、所需、实际使用位数|
|used_slot_ids|按分配顺序排列的 ID 字符串数组|
|refund、status|两位小数的元金额字符串、分级字符串|

Markdown 按订单列出上述核算信息。工具不核验曝光真实性、跨文件占用或合同效力，不锁定库存或执行付款。

## 资源索引

- `engine.py` 提供离线计算、演示和报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
