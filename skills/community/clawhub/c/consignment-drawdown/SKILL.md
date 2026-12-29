---
name: consignment-drawdown
display_name: "寄售转售结算与货权核销"
version: "1.0.0"
description: "Track consigned lots, price resales by owner and effective date, and reverse linked returns."
description_zh: "按货主、批次和库位核销未售数量，计算转售应付并按原销售价冲销退货。"
---
# 寄售转售结算与货权核销

适用于寄售对账、跨库调拨复核和退货核销。仅为辅助工具，不构成最终审计或付款依据。
口径标记为拟议 / PENDING_POLICY_PARAM，无额外可配置预警阈值。

## 使用示例

在仓库根目录运行。Python 3.10+，仅使用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input 430_consignment_drawdown/input.json --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一，`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
输入或参数错误返回 1，错误写入标准错误流。成功生成报告返回 0，仅开启 `--strict-exit` 且存在 CRITICAL 时返回 2。
演示含超卖和超退，严格模式返回 2。

可将以下示例保存为上述 input.json（UTF-8，允许 BOM）。

```json
{
  "prices": [
    {"owner":"O","effective":"2026-01-01","price":"8.125"},
    {"owner":"O","effective":"2026-02-01","price":9}
  ],
  "events": [
    {"id":"R","type":"receipt","date":"2026-01-01","owner":"O","lot":"L","location":"A","qty":10},
    {"id":"T","type":"transfer","date":"2026-01-02","lot":"L","source":"A","target":"B","qty":6},
    {"id":"S","type":"sale","date":"2026-01-03","lot":"L","location":"B","qty":4},
    {"id":"U","type":"return","date":"2026-02-01","sale_id":"S","qty":1}
  ]
}
```

示例应付增加 32.50 元，退货冲回 8.12 元，余额 24.38 元。A 库余 4，B 库余 3，差异 0，退出码 0。

## JSON 输入

顶层仅有 prices 和 events 两个数组。以下字段均必填，拒绝重复键及多余字段。
标识符为 1 至 64 个 Unicode 字母、文字、数字、下划线或短横线，区分大小写。
日期为有效 YYYY-MM-DD。数值为普通十进制 JSON 数字或同形字符串，整数部分 1 至 24 位，小数部分可省略或 1 至 8 位，
字符串允许前导零。禁用布尔值、指数、非有限数及空白。负零按零处理。

- prices 可空。每行 owner 货主、effective 生效日、price 非负单价（元）。同货主日期严格递增，直至下次调价前有效。
- events 非空。每行含全局唯一 id、type、date、正整数 qty（允许小数部分全零）。按日期非递减排列，同日按数组顺序执行。

|type|另需字段|规则|
|---|---|---|
|receipt|owner, lot, location|每批 lot 全局仅收货一次，绑定货主和初始库位|
|transfer|lot, source, target|已收货批次，源库和目标库必须不同，不产生应付|
|sale|lot, location|已收货批次，按销售日最近已生效的货主价产生应付|
|return|sale_id|仅引用在先销售 id，按原价冲回并回补原库原批次|

## 边界与核销

|条件|处理|
|---|---|
|销售日早于首价或无该货主价|NO_PRICE|
|销售日等于生效日或在其后、下一价之前|使用该生效价，零价有效|
|销售或调拨量小于、等于本批本库余量|扣减后有余、恰好清零|
|销售或调拨量大于余量（未知库位余量为零）|OVERSALE 或 OVERTRANSFER|
|退货量小于、等于原单剩余可退量|部分冲销、全部冲销|
|退货量超过剩余量或原销售被拒|EXCESS_RETURN 或 REJECTED_SALE|

以上冲突均为 CRITICAL，整笔跳过并继续处理，超卖与缺价可同时报告。无效引用、倒序、重复标识等输入错误终止报告。
每笔销售未退数量乘原单价，以 Decimal ROUND_HALF_UP 舍入至分。退货变动为退后减退前的该笔应付，分次退清无尾差。
按货主汇总已入账变动。仅支持单币种、每货主一套价格、整件计量，不处理税费、付款流水或实物盘点。

## JSON 输出

所有数量、单价和金额均为字符串，数量无小数，单价去尾零，金额固定两位。

|顶层字段|内容|
|---|---|
|title, policy, disclaimer|标题、拟议标记、辅助工具及冲突说明|
|alerts|数组，每项 level（CRITICAL）、id（事件）、code（见边界表）、message、requested（申请量）、available（可用量，缺价或原单被拒为 null）|
|entries|已入账销售及退货数组，每项 id、type、date、sale_id（销售自身或关联销售）、owner、lot、location、qty、price（原价）、change（应付增减）|
|inventory|逐批数组，每项 owner、lot、received（收货）、net_sold（售出减退回）、unsold（库存合计）、difference（收货减净售减库存）、locations（库位到余量的对象）|
|payable, total_payable|货主到应付余额的对象（含零余额）、合计应付|

## 资源索引

- `engine.py` 提供离线 CLI、演示和报告。
- `test_engine.py` 提供 unittest 边界、文档示例和命令行验证。
