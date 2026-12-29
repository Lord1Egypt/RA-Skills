---
name: factoring-advance-recourse
display_name: "保理预付款与追索敞口"
version: "1.0.0"
description: "Replay dated collections and defaults to estimate factoring advances, fees and seller recourse by facility."
description_zh: "离线核算争议及集中度剔除、预付款、留存释放、服务费和卖方追索。"
---
# 保理预付款与追索敞口

适用于应收款转让前试算或按融资方案复盘。仅为辅助测算工具，须经专业复核，不构成最终审计结论。
全部规则、阈值、输入比例与示例均为**拟议 / PENDING_POLICY_PARAM**。仅使用脱敏数据。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一，路径为 `-` 时读取标准输入。支持 UTF-8（可带 BOM）。
`--format json|md` 默认 md。有效输入返回 0，带 `--strict-exit` 且有 CRITICAL 时返回 2（演示含违约）。
参数、文件或数据无效返回 1，错误写入标准错误。帮助用 `-h` 或 `--help`。

```json
{
  "as_of": "2026-02-01",
  "facilities": [{
    "id": "F-A", "start": "2026-01-01",
    "cap_pct": 100, "advance_pct": 80, "annual_fee_pct": "3.65", "recourse_pct": 75,
    "debtors": [{"id": "D-A", "face": 10500, "disputed": 500}],
    "events": [
      {"id": "E-A", "date": "2026-01-31", "debtor": "D-A", "kind": "collection", "amount": 10000}
    ]
  }]
}
```

示例剔除争议 500.00，预付 8000.00，留存 2000.00。30 天计费 24.00，释放 1976.00。仅 WARNING，严格模式返回 0。

## 输入结构

示例展示全部字段，均必填。拒绝多余字段及重复键。日期为公历 YYYY-MM-DD。
标识符区分大小写，1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、下划线或短横线。
数值接受普通十进制 JSON 数字或字符串，最多 32 字符，不接受指数、布尔、空白或非有限数。
金额单位元，0 至 10 的 15 次方，最多两位小数。百分数 0 至 100，最多六位小数，80 表示 80%。负零归零。

- 根对象含截止日 as_of、非空方案数组 facilities。
- 每个方案含唯一 id、起始日 start、集中度 cap_pct、预付率 advance_pct、年服务费率 annual_fee_pct、追索率 recourse_pct，以及以下两数组。
- debtors 非空，每户一条。id 在方案内唯一，face 为正面额，disputed 为争议额。多笔先按债务人合并。
- events 可空。每条含方案内唯一事件 id、日期 date、本方案债务人标识 debtor、类型 kind、正金额 amount。仅录入合格部分的回款 collection 或整户剩余合格款违约 default。

## 拟议规则与边界

|项目|条件及处理|
|---|---|
|时间|start ≤ date ≤ as_of，方案内按日期非降序，同日按输入顺序。空事件也须 start ≤ as_of|
|争议|disputed 大于面额报错，等于面额则全剔除。正争议触发 WARNING / DISPUTED|
|集中度|固定基数 pool 为全部面额减争议。单户上限 cap 为 pool × 集中度，按分四舍五入。净额小于或等于上限全纳入，超过部分剔除并报 WARNING / CAP_EXCESS。零池允许|
|预付|逐户合格额 × 预付率舍入至分，差额为初始留存。比例两端均允许|
|计费|各户按期初未偿预付本金 × 实际日数累计，乘年服务费率并除以 365，累计舍入至分后扣除此前已计费用。含前日不含当日，同日零天|
|回款|不得超过未结合格款。先还本金，再抵待付费用，余额释放给卖方。抵费和释放均冲减留存|
|违约|金额必须等于未结合格款，否则输入无效。触发 CRITICAL / DEFAULT，即使追索率为零。剩余留存损失，未偿本金 × 追索率舍入为卖方追索，差额为保理方损失。结清后禁止继续记账|
|截止|未结户上次计费日早于截止日时自动补计至截止日。未抵费用单列，不并入本金追索|

所有金额舍入采用 Decimal ROUND_HALF_UP。方案和债务人独立结算，按户舍入后求和。
集中度不按剔除后的池重新迭代。仅模拟单次起始放款，不处理追加融资、部分违约、违约后追偿、税费、复利或跨户抵销。违约由输入指定，不推断法律责任。

## JSON 输出

金额均为两位小数字符串，比例为去尾零的百分数字符串，days 为整数。数组按输入顺序，补计行按债务人顺序追加。

- 根对象含 title、policy、disclaimer、as_of、facilities、alerts。
- alerts 每条含 level、code（见边界表）、facility、debtor、amount（争议额、超限额或违约额）。
- facilities 每项含 id、start、pool、cap、rates（输入的四个同名比例）、debtors、totals、ledger。
- debtors 每项含 id 及下表金额。totals 为同一组金额逐项合计，无 id。

|金额字段|含义（依次对应）|
|---|---|
|face, disputed, excluded, eligible|面额、争议、仅超限剔除额、合格额|
|advance, holdback, collected, defaulted|初始预付、初始留存、累计回款、违约额|
|open_balance, principal, reserve|未结合格款、剩余本金、剩余留存|
|fee, fee_paid, fee_due|累计服务费、已抵费、待付费|
|released, reserve_loss, recourse, factor_loss|累计释放、留存损失、卖方本金追索、保理方本金损失|

ledger 每行含 id、date、debtor、kind、amount（同输入，补计行为 null 标识、accrual 类型、零金额），
days（本户间隔天数）、charge（新增费）、fee_paid、released、recourse（本次抵费、释放、追索），
principal、reserve、fee_due（处理后的本户本金、留存、待付费）。

## 资源索引

- `engine.py` 离线计算与报告入口
- `test_engine.py` 边界、勾稽、示例与命令行回归测试
