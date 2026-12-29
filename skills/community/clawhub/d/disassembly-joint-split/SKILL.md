---
name: disassembly-joint-split
display_name: "联产品可变现净值分摊"
version: "1.0.0"
description: "Allocate joint cost by net realizable value and reconcile cent differences."
description_zh: "按产量、最终单价和后续加工费计算联产品净值，分摊联合成本并复核尾差。"
---
# 联产品可变现净值分摊

适用于同批次联产品分离后的成本测算和对账。仅供辅助核算，须人工复核，不构成最终审计结论。
核算口径标记为 **拟议 / PENDING_POLICY_PARAM**。没有可配置的业务阈值。
不验证价格来源、加工费凭证、计量单位或会计政策适用性。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下方 JSON 保存为 UTF-8 文件 `input.json`（可带 BOM）。

```json
{
  "joint_cost": "100.00",
  "products": [
    {"id": "B", "units": 4, "final_price": 10, "separable_cost": 10},
    {"id": "A", "units": "2.00", "final_price": "20", "separable_cost": "10.00"},
    {"id": "C", "units": 3, "final_price": 10, "separable_cost": 0}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例净值均为 30 元，权重均显示为 0.33333333。A 获得 0.01 元尾差。
按输入顺序 B、A、C 分摊 33.33、33.34、33.33 元，单位成本为 10.83、21.67、11.11 元。
内置演示含两项正净值及一项负净值，整批暂停。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 正常返回 0。出现 CRITICAL 时仍输出报告，加 `--strict-exit` 返回 2，否则返回 0。
- 参数、文件或输入无效时错误写入标准错误，返回 1。

## JSON 输入

所有字段必填，拒绝额外字段、重复键和重复 ID。数值可用 JSON 数字或十进制字符串，
整数部分 1 至 24 位 ASCII 数字，可带负号和小数部分。禁止布尔、指数、空格和非有限数，负零按零处理。

|字段|含义与边界|
|---|---|
|joint_cost|非负联合成本（元），最多 2 位小数|
|products|1 至 1000 个产品对象|
|products[].id|区分大小写的唯一字符串，1 至 64 个 Unicode 字母或数字、下划线、点、短横线|
|products[].units|产量，严格大于 0，最多 6 位小数|
|products[].final_price|非负最终单价（元），最多 6 位小数|
|products[].separable_cost|该产品整批后续加工费（元），非负，最多 2 位小数|

## 计算规则与边界

销售额 = 产量 × 最终单价。可变现净值 = 销售额 − 后续加工费。两者保留精确值。

|条件|处理|
|---|---|
|任一净值 < 0|NEGATIVE_NRV，整批暂停，即使合计为正也不分摊|
|净值合计 = 0|ZERO_TOTAL_NRV，整批暂停，可与负净值同时触发|
|合计 > 0 且每项净值 ≥ 0|权重 = 净值 ÷ 合计，零净值分摊零元|
|联合成本 = 0 且权重有效|联合成本分摊额均为零，照计加工费|
|尾差为正或负|全部计入净值最大的产品，并列取 ID 按 Unicode 码点升序第一项|
|调整后分摊额 < 0|RESIDUAL_CONFLICT，保留拟调整信息并暂停整批分摊|

初分额 = 联合成本 × 产品净值 ÷ 净值合计，逐项四舍五入到分。尾差 = 联合成本 − 初分额之和。
总成本 = 调整后分摊额 + 后续加工费。单位成本 = 总成本 ÷ 产量。
使用 Decimal 和 ROUND_HALF_UP。展示权重不参与分摊，其和可能略偏离 1。核对合计时使用分摊额。

## JSON 输出

所有计算数值均为十进制字符串。金额固定两位，权重固定八位，产量、单价、销售额及净值去掉小数末尾零。

|顶层字段|内容|
|---|---|
|title、policy、disclaimer|技能名称、拟议标记、人工复核声明|
|joint_cost、total_nrv|联合成本、净值合计|
|residual、residual_id|尾差和拟调整 ID，未初分时均为 null，尾差为零时 ID 为 null|
|allocated_total|调整后分摊合计，暂停时为 null|
|products|输入顺序的明细数组|
|alerts|提示数组，正常为空。每项含 level（CRITICAL）、code（见边界表）、id（整批为 null）、message（中文说明）|

每项明细包含输入字段 id、units、final_price、separable_cost，以及 sales_value（销售额）、
nrv（净值）、weight（权重）、allocated_joint_cost（调整后分摊额）、total_cost（总成本）、
unit_cost（单位成本）。暂停时后四项均为 null。

## 资源索引

- `engine.py` 提供离线 CLI、脱敏演示和报告。
- `test_engine.py` 覆盖计算边界、输入校验、文档示例及命令行退出码。
- `SKILL.md` 提供输入模板与核算规则。
