---
name: marketplace-refund-reserve
display_name: "平台退货滞后准备金估算"
version: "1.0.0"
description: "Estimate merchant refund reserves for unreturned orders from unconditional first-return probabilities."
description_zh: "根据未退订单日龄和无条件首退概率，估算各商户待退款准备金并检查存活冲突。"
---
# 平台退货滞后准备金估算

适用于同一退货分布下的未退订单快照。窗口、概率和退款比例均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助估算，不构成最终审计结论或入账依据。不推断平台规则，不拟合分布，不处理多次退款或跨币种换算。

## 使用示例

在仓库根目录运行，需 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "return_mass": [{"day": 1, "mass": 0.2}, {"day": 7, "mass": "0.3"}],
  "orders": [
    {"order_id": "A", "merchant_id": "M", "value": "120", "age": 1, "refund_fraction": "0.8"},
    {"order_id": "B", "merchant_id": "M", "value": 80, "age": 7, "refund_fraction": 1}
  ]
}
```

A 的条件概率为 0.3 / 0.8 = 0.37500000，可退 96.00 元。B 到期，准备金 0.00 元。
商户 M 与平台各合计 36.00 元，退出码 0。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
正常退出 0。输入错误写入标准错误并退出 1。冲突仍输出报告，指定 `--strict-exit` 时退出 2，否则退出 0。
演示中总首退概率为 1，B 存活冲突。

## 输入

仅接受示例所示字段，全部必填，禁止重复键。两个数组均不能为空。
数值接受普通十进制数或数字字符串，整数部分 1 至 36 位，小数部分最多 18 位，允许负零。
拒绝负数、布尔值、指数表示、非有限值和数字字符串中的空白。

|字段|约束与含义|
|---|---|
|return_mass[].day|非负整数日，严格递增，最后一日为窗口末日，未列日概率为零|
|return_mass[].mass|该日无条件首次退货概率，单项及总和均在 [0,1]|
|orders[].order_id / merchant_id|非空可打印字符串，首尾无空格，订单号全局唯一，商户号可重复，区分大小写|
|orders[].value|非负订单金额，单位元|
|orders[].age|非负整数，已观察至该日结束，允许第 0 日|
|orders[].refund_fraction|可退款比例，范围 [0,1]|

## 规则与边界

令 T 为全部首退概率之和，C 为 day ≤ age 的概率之和，S = 1 − C，R = T − C。
未退订单未来首退条件概率为 R / S。准备金为 value × refund_fraction × R / S。
未分配的 1 − T 表示窗口内始终未退的概率。

|条件|结果|
|---|---|
|T > 1 或日期重复、倒序|拒绝输入|
|S = 0，含已到期订单|优先标记 CRITICAL，拒算该单，暂停所有汇总|
|S > 0 且 age < 窗口末日|按条件概率计算，T = 1 时条件概率为 1|
|S > 0 且 age 等于或超过窗口末日|已到期，条件概率和准备金均为零|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、参数标记和辅助工具声明。窗口末日 `window_day` 与总概率 `total_mass` 为十进制字符串。
- `orders[]` 按输入顺序返回 `order_id`、`merchant_id`、`age`、可退额 `refundable`、`cumulative_mass`（C）、`survival`（S）、`remaining_mass`（R）、布尔值 `expired`、条件概率 `probability` 和准备金 `reserve`。冲突订单最后两项为 null。
- `alerts[]` 无冲突时为空，否则逐单返回 `level`（CRITICAL）、`code`（IMPOSSIBLE_SURVIVOR）、`order_id` 和 `message`。
- `merchants[]` 按首次出现顺序给出 `merchant_id`、`reserve`。`total_reserve` 为平台合计。存在冲突时 `merchants` 和 `total_reserve` 均为 null。
- 数值输出为十进制字符串，日龄和天数无小数。金额保留两位，条件概率保留八位，其他概率去尾零。各层分别从未按显示位数舍入的金额计算，输出采用 ROUND_HALF_UP，明细显示值之和可能与合计有尾差。

## 资源索引

- `engine.py` 提供离线命令行与内置演示。
- `test_engine.py` 提供边界、冲突、输入和命令行测试。
