---
name: pharma-pack-serial
display_name: "药品拆零包装结余复核"
version: "1.0.0"
description: "Reconcile sealed packs and loose units in dispensing order and flag inventory conflicts."
description_zh: "按订单顺序优先使用散量，核对开包数、结余和缺货量。"
---
# 药品拆零包装结余复核

适用于单品、同一规格、同一库存池的顺序试算。仅供库存复核辅助使用，不构成最终审计结论或发药指令。
不检查处方、批号、效期或实物，不写回库存。存在冲突时请人工复核后再使用结果。

## 使用示例

在技能目录下用 Python 3.10+ 运行。将下列 UTF-8 JSON 保存为 `input.json`。

```json
{
  "sealed_packs": 2,
  "units_per_pack": 12,
  "open_balance": 3,
  "orders": [
    {"id": "A", "quantity": 8},
    {"id": "B", "quantity": 20},
    {"id": "C", "quantity": 7}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例与演示相同。A 用散量 3 并开 1 包，余 7。B 需开 2 包，库存仅 1 包，缺 1 单位，整单跳过。
C 用完散量 7。期初 27，累计试发 15，余 1 包共 12 单位。上述两条命令分别返回 2 和 0。

命令格式为 `python engine.py (--demo | --input PATH) [--format {json,md}] [--strict-exit]`。
两种来源必选其一，默认输出中文 Markdown。可用 `-h` 或 `--help` 查看帮助。
正常及仅警告返回 0。存在 CRITICAL 时仅在启用 `--strict-exit` 时返回 2，仍输出报告。
参数、文件或输入错误返回 1，错误写入标准错误。

## 输入约定

所有字段必填，拒绝多余字段及重复键。数量用 JSON 数字或十进制字符串，
整数部分和小数部分各最多 60 位，只允许全零小数部分。负零归零，不接受前导零、
加号、空白、科学计数、非有限数或布尔值。以最小不可分单位计数。

|字段|类型及约束|
|---|---|
|sealed_packs|期初未开封包数，非负整数|
|units_per_pack|每包单位数，正整数|
|open_balance|期初散量，非负整数|
|orders|非空对象数组，按原顺序处理，不排序|
|orders[].id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、短横线、下划线或 U+4E00 至 U+9FFF 汉字|
|orders[].quantity|本单需求单位数，正整数|

## 规则与边界

复核规则及未确认阈值均为 **拟议 / PENDING_POLICY_PARAM**。无其他可配置阈值。

|条件|处理|
|---|---|
|期初散量小于每包单位数|正常试算|
|期初散量等于或大于每包单位数|CRITICAL，LOOSE_GE_PACK，保留原数试算，不自动封包|
|需求小于或等于散量|只用散量，等于时散量清零|
|需求大于散量|差额除以规格，整除取商，有余数再加一包|
|需开包数小于或等于余包|足额试发，新开包剩余单位转入下单可用散量，等于时余包清零|
|需开包数大于余包|CRITICAL，INSUFFICIENT_PACKS，整单不扣减，后续继续|

逐单验证期初总量 = 累计试发 + 当前余包 × 每包单位数 + 当前散量。
全程 Decimal 精确计数，输出按 ROUND_HALF_UP 保留零位小数。

## JSON 输出

所有数量均为十进制整数字符串。顶层对象包含以下字段。

- `title`、`policy`、`disclaimer` 分别为标题、拟议标记和辅助工具声明字符串。
- `opening` 对象含 `sealed_packs`、`units_per_pack`、`open_balance` 和期初总单位数 `total_units`。
- `orders` 数组逐单保留 `id`、`quantity`，另含下表字段。
- `closing` 对象含期末 `sealed_packs`、`open_balance`、`total_units` 和累计 `dispensed`。
- `alerts` 为风险对象数组，无风险时为空。每项含 `level`（CRITICAL）、`code`（见边界表）、
  `order_id`（订单标识字符串，期初冲突为 null）和 `message`（中文说明字符串）。

|逐单字段|含义|
|---|---|
|used_open|实际使用的原有散量|
|required_packs|满足需求所需新开包数|
|opened_packs|试算实际开包数|
|dispensed|本单试发单位数，缺货时与 used_open、opened_packs 均为 0|
|shortage_units|需求超出本单处理前库存的单位数，足量为 0|
|sealed_packs、open_balance、total_units|处理后余包、散量、折合总单位数|

## 资源索引

- `engine.py` 提供命令行、演示、库存计算和报告。
- `test_engine.py` 包含标准库 unittest 回归测试。
