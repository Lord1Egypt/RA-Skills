---
name: ecom-sku-margin-floor-calc
display_name: "跨境/国内电商 SKU 毛利底线、平台佣金/FBA 物流、汇损与退货率盈亏平衡测算器"
version: "1.0.0"
description: "Estimate per-shipment profit, returns, fulfillment costs, break-even price and advertising headroom across channels."
description_zh: "按发货件核算跨境与国内渠道的成本、退款、净利润和保本边界，检查净利率底线。"
---
# 使用示例

适用于选品、调价和广告预算复核。Python 3.10+，仅标准库。从仓库根目录运行。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md`，默认 json。
有效输入默认退出 0，加 `--strict-exit` 后任一 CRITICAL 返回 2，否则 0。演示含正常和亏损件。
参数、文件、结构或数据无效返回 1，错误写入 stderr。`-h` 或 `--help` 查看帮助。

将以下内容存为 UTF-8 的 input.json。示例每件净收入 80.00，总成本 61.60，净利润 18.40。

```json
{
  "margin_floor_pct": 10,
  "skus": [{
    "id": "A-01", "channel": "FBA", "price": 100,
    "cogs": 30, "domestic_freight": 2, "international_freight": 5,
    "duty": 2, "vat": 1, "outbound": 4, "pick_pack": 2,
    "monthly_storage": 0.50, "storage_months": 2, "return_fee": 5,
    "commission_pct": 10, "payment_pct": 2, "fx_pct": 1,
    "return_pct": 20, "damage_pct": 25, "restock_loss_pct": 10,
    "ad_share_pct": 40, "acos_pct": 20
  }]
}
```

## 输入

根对象必填非空对象数组 `skus`，可选 `margin_floor_pct`，默认 10%，默认和自定义底线均为**拟议 / PENDING_POLICY_PARAM**。
禁止未知字段和重复键。下表为每条记录必填项，无费用填 0。

|字段|含义|
|---|---|
|id, channel|全批唯一记录标识、渠道。均为 1–64 位字符串，允许英文字母、数字、汉字（一至龥）、下划线及短横线，首位不能为符号，区分大小写|
|price|正售价 P|
|cogs, domestic_freight, international_freight, duty, vat|EXW 或采购成本、国内头程、国际运费、关税、不可抵扣增值税，合计到仓成本 L|
|outbound, pick_pack|每件不可退回的出库运费、FBA 或第三方仓拣配费|
|monthly_storage, storage_months|每件月仓储费、平均占仓月数（0–1200，可含小数）|
|return_fee|每退一件的逆向运费及处理费合计|
|commission_pct, payment_pct, fx_pct|平台佣金、支付手续费、换汇损耗率|
|return_pct, damage_pct, restock_loss_pct|全额退款退货率 r、退货中不可再售比例 d、其余退货的整备或处置损失率 h|
|ad_share_pct|广告归因销售额占原销售额比例 s|
|acos_pct 或 tacos_pct|严格二选一，广告费占归因销售额或原销售额百分比，范围 0–10000%。s 为零时只能填 tacos_pct|

数值接受普通十进制 JSON 数字或数字字符串，非负，允许负零，不接受布尔值、指数、空白或百分号。
整数部分最多 12 位。金额上限 999999999999，最多两位小数。其余最多六位小数，百分数除广告费率特例外均在 0–100，10 表示 10%。

## 计算与边界

以下比例均先除以 100。假设同币种、一单一件，费率及退货结构随售价保持不变。

- 留存率 k = 1 − r，净收入 R = P × k。退货货损 = L × r × [d + (1 − d) × h]，可回收货值不重复计费。
- B = L × k + 退货货损 + r × return_fee + outbound + pick_pack + monthly_storage × storage_months。
- 实际广告占比 t = TACoS 或 ACoS × s。佣金随退款退回，支付费、汇损和广告费按原价计。
- a = k × (1 − 佣金率) − 支付费率 − 汇损率。总成本 C = B + 佣金 + 支付费 + 汇损 + 广告费。净利润 N = R − C = P × (a − t) − B。
- 净利率 = N / R，ROI = N / C。保本 ACoS 上限 = (P × a − B) / (P × s)，无归因销售或广告前已亏损时为 null。上限按保本计算，不含拟议利润要求。
- a > t 时保本售价为 B / (a − t) 向上取至分，最低 0.01。a = t 且 B = 0 时任意正价保本，返回 0.01。其余无解返回 null。

|条件|结果|
|---|---|
|N < 0|NEGATIVE_MARGIN|
|R = 0|NO_NET_REVENUE，净利率 null，跳过底线比较|
|R > 0 且净利率 < 拟议底线|BELOW_FLOOR|
|净利率等于或高于拟议底线|不触发底线告警|
|无可保本正价|NO_BREAK_EVEN|
|C = 0|ROI 为 null|

## 输出与限制

JSON 根对象含字符串 title、policy、disclaimer、margin_floor_pct 和按输入顺序排列的 skus。
每条记录含下列字段。

- id、channel、price、landed（到仓）、refund（预计退款）、net_revenue、total_cost、net_profit、exact_profit（未舍入净利润）。
- costs 对象含 sold_goods（留存商品）、return_loss、return_handling、outbound、pick_pack、storage、commission、payment、fx、ads。
- net_margin_pct、roi_pct、tacos_pct、break_even_price、max_acos_pct。未定义值见上，Markdown 用 — 表示。
- alerts 为上述代码数组，可同时触发。level 有告警为 CRITICAL，空数组为 OK。

数值输出为定点字符串，底线六位小数，除未舍入净利润和保本售价外其余展示值按 ROUND_HALF_UP 保留两位。
分项独立舍入可能有尾差，告警按未舍入值比较。广告上限为近似展示，投放前应用实际费率复算。
本工具按列明成本检查净利率，不推断平台条款、部分退款、进项抵扣、汇率或其他费用。
仅作情景测算辅助工具，不构成最终审计、税务或定价意见。

## 资源索引

- `engine.py` 计算、演示与报告入口
- `test_engine.py` 边界算例与命令行回归测试
