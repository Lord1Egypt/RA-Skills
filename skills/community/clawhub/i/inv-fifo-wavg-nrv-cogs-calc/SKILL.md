---
name: inv-fifo-wavg-nrv-cogs-calc
display_name: "存货计价（先进先出 FIFO / 加权平均 / LIFO）结转成本与成本与可变现净值孰低（NRV）跌价核算器"
version: "1.0.0"
description: "Replay inventory by SKU, compare four cost methods and audit NRV reserves."
description_zh: "逐项复核收发退流水、期末成本、库龄、毛利差额及跌价准备。"
---
# 存货计价与跌价复核

适用于可互换存货的单期结账及方法敏感性分析。按 IAS 2 / CAS 1 的成本与可变现净值孰低思路逐项核算。
LIFO 仅供模拟，不作为入账选项。本辅助工具不构成最终审计或纳税结论。

## 使用示例

在本目录运行，Python 3.10+，仅标准库。

```shell
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input ledger.json --format json --strict-exit
```

`--demo` 与 `--input` 必选其一。只有 `--input -` 读取标准输入。读取名为 `-` 的文件时，用 `--input ./-`、Windows 下的 `--input .\-` 或文件的绝对路径。文件读取失败时返回 1，不回退到标准输入。
文件和标准输入均使用 UTF-8，开头可有一个 BOM。重复 BOM 或无效 UTF-8 均返回 1。
`--format` 取 json 或 md（默认）。成功返回 0，加 `--strict-exit` 时有 CRITICAL 返回 2（演示即此情形），仅 WARN 返回 0。
参数或输入错误返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

以下 ledger.json 示例应返回 0，FIFO 结转 20.00，期末 34.00，NRV 30.00，应提 4.00。

```json
{
  "start":"2026-01-01","end":"2026-01-31","method":"fifo",
  "age_days":180,"materiality":"5.00",
  "items":[{
    "sku":"SKU_A","estimated_selling_price":13,"completion_costs":1,
    "selling_costs":2,"booked_reserve":4,
    "transactions":[
      {"id":"O","date":"2025-12-01","type":"opening","qty":3,"unit_cost":10},
      {"id":"P","date":"2026-01-02","type":"purchase","qty":2,"unit_cost":12,"obsolete":false},
      {"id":"S","date":"2026-01-03","type":"sale","qty":3,"unit_price":16},
      {"id":"R","date":"2026-01-04","type":"sale_return","qty":1,"ref":"S"}
    ]
  }]
}
```

## 输入约定

拒绝未知、重复或缺失必填字段。字段名和字符串值不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后也不接受。字符串外可使用标准 JSON 空白。
数值可用 JSON 数字或十进制字符串，非负，整数部分 1 至 12 位，小数最多两位，两种写法均不接受科学计数法或布尔值。
数量与天数为正整数。金额为元。标识符以英文字母开头，后续可用英文字母、数字、下划线、短横线，总长 1 至 40，区分大小写。

- 根对象必填 start、end（YYYY-MM-DD，含两端，开始不晚于结束）、items（非空数组）。
- 可选 method 为 fifo（默认）、moving 或 periodic。可选 age_days 默认 180，materiality 默认 0，均属拟议 / PENDING_POLICY_PARAM。
- 每项必填唯一标识 sku、单位估计售价 estimated_selling_price、单位完工成本 completion_costs、单位销售费用 selling_costs（含适用相关税费）、期末已提总额 booked_reserve、非空数组 transactions。
- 流水必填全局唯一标识 id、date（同上格式）、type、qty。每项日期非递减，同日按数组顺序。opening 须在开始日前，其他须在期内。

|type|额外必填|处理|
|---|---|---|
|opening / purchase|unit_cost|期初或采购，可选 obsolete 布尔值，默认 false|
|sale|unit_price|销售出库，按单价计收入|
|sale_return|ref|引用同项此前 sale，按原售价冲收入，逆发出顺序恢复原层及库龄|
|purchase_return|ref|引用同项此前 purchase，按原价冲采购，优先冲原层，余量按方法顺序发出|

退回累计不得超过原数量。采购退回的退款与转出成本差额计入结转成本，可能形成负结转调整。
未覆盖跨期退货、个别计价、合同分组、原材料特殊测试、跌价转回分录及实际纳税调整。

## 核算与边界

采用 Decimal，金额按 ROUND_HALF_UP 到分。期末成本为减值前金额。期初加净采购减结转成本等于期末成本。
FIFO 先发最早层，lifo 先发最新层。moving 每次出库按当前金额乘出库数量占比取分并冲余额，销退按原销售剩余成本与剩余数量比例取分。
periodic 将期初加净采购金额乘净销量除以可供量，取分为结转成本，尾差留期末，可供量为零时成本为零。
两种平均法用 FIFO 模拟实物库龄。差额为各方法减入账方法，毛利为净收入减结转成本，应税所得差额假设只有结转成本变化，未计跌价扣除。

|条件|输出|
|---|---|
|任一时点数量 < 0|NEGATIVE_STOCK，CRITICAL，保留首条异常提示，暂停该项计价|
|数量 = 0 / > 0|无剩余层 / 逐层计算期末日减入库日|
|库龄 < / = / > age_days|未达 / 达到 / 达到，达到报 AGED，陈旧标识报 OBSOLETE，均为 WARN|
|单位售价减完工及销售成本，再乘期末数量|原始 NRV，计量下限为零|
|计量 NRV < / = / > 成本|应提差额 / 零 / 零|
|已提 < / = / > 应提|UNDER_BOOKED 严重 / 无 / EXCESS_RESERVE 警告|
|正缺口 < / = / > materiality|material 为假 / 真 / 真，少提始终 CRITICAL|

只有入账方法产生计价和库龄预警。其他情景保留各自标识。

## JSON 输出

所有数值为定点字符串，金额两位小数。标识位为布尔值。

- 根对象 start、end、method、age_days、materiality、policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）、items、alerts。
- alerts 数组元素含 sku、level（WARN 或 CRITICAL）、code（见边界表）、message。
- items 数组元素含 sku、beginning、net_purchases、revenue、ending_qty、unit_nrv、booked_reserve、nrv、methods。负库存项省略 nrv 且 methods 为空对象。
- methods 的 fifo、moving、periodic、lifo 各含 cogs、ending_cost、gross_profit、gross_profit_delta、taxable_income_delta、required_reserve、shortfall（非负缺口）、material、carrying_amount（成本减应提）、layers。
- layers 数组元素含 id、date、qty、age_days、aged、obsolete、source_unit_cost（原入库单价，平均法不用于还原层金额）。

## 资源索引

- engine.py 提供 CLI 和 calculate(data)。
- test_engine.py 提供 unittest 边界与进程测试。
