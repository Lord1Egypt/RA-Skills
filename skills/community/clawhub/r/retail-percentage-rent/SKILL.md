---
name: retail-percentage-rent
display_name: "商铺营业额提成租金与起算点"
version: "1.0.0"
description: "Calculate annual percentage rent, reconcile advances and check declared rent."
description_zh: "按年保底和提成率测算起算点、提成租金、应补或应退，并核对申报年租金。"
---
# 商铺营业额提成租金与起算点

适用于同一商铺、同一年度、同一币种的单档提成租约。年保底、费率及起算点均标记为拟议 / PENDING_POLICY_PARAM。仅作辅助测算，不构成最终审计或结算依据。

## 使用示例

在仓库根目录运行。将下方 JSON 存为 UTF-8 文件 `rent.json`。

```json
{
  "annual_base": "120000",
  "rate": "0.06",
  "sales": "2500000",
  "returns": [{"id": "R1", "amount": "40000"}],
  "exclusions": [{"id": "X1", "amount": "60000"}],
  "advances": [{"id": "A1", "amount": "60000"}, {"id": "A2", "amount": "60000"}],
  "declared_rent": "144000"
}
```

```bash
python -X utf8 scripts/engine.py --input rent.json --format json --strict-exit
python -X utf8 scripts/engine.py --input rent.json --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

文件示例净销售额 2400000.00 元，起算点 2000000.00 元，提成 24000.00 元，年租金 144000.00 元，应补 24000.00 元，应退 0.00 元，无冲突。内置演示改报 145000.00 元，严格模式返回 2。

- `--demo` 和 `--input <path.json>` 必选其一，路径为 `-` 时读取标准输入。支持 UTF-8 BOM。
- `--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
- 默认成功生成报告返回 0。加 `--strict-exit` 后有 CRITICAL 返回 2，其余报告返回 0。参数或输入无效返回 1，错误写入标准错误，无结算报告。

## JSON 输入

根对象仅接受下列字段，除申报值外均必填。各层禁止重复键和额外字段。数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，禁止指数、布尔值、非有限数及空白。金额单位元，非负，最多两位小数，负零归零。

|字段|含义与约束|
|---|---|
|annual_base|年保底 B|
|rate|提成率 r，0 < r ≤ 1，最多 12 位小数，6% 填 0.06|
|sales|扣减前销售额|
|returns / exclusions|退货、排除项明细数组|
|advances|本年度预付租金明细数组|
|declared_rent|可选，抵扣预付款前的申报年租金|

每个数组可为空，最多 10000 条。明细仅含 `id` 与正金额 `amount`。ID 为 1 至 64 位 ASCII 字母、数字、下划线、点或短横线，区分大小写，同数组内唯一。退货和排除项共用销售明细 ID，同一笔不得跨类扣减。预付款使用独立凭证 ID。无法识别同一笔被赋予不同 ID 的情形，需事先核实明细及年度归属。

## 计算规则与边界

使用 Decimal 和 ROUND_HALF_UP。净销售额 N = 销售额 − 退货 − 排除项。起算点 B/r 仅展示时舍入到分。提成取 r × max(N − B/r, 0)，等价计算为 max(N × r − B, 0)，舍入到分后加 B 得年租金 T。预付合计记为 A。

|条件|结果|
|---|---|
|扣减重叠、N < 0 或费率越界|拒绝输入|
|N 低于或等于起算点|提成为零|
|N 高于起算点|仅超出部分计提|
|T > A / T = A / T < A|应补 T − A / 两项均零 / 应退 A − T|
|申报值与 T 不等|保留测算并报告 CRITICAL|

## JSON 输出

单个对象，金额均为两位小数字符串。

|字段|含义|
|---|---|
|title / policy / disclaimer|标题、拟议参数标记、辅助工具声明，均为字符串|
|annual_base / rate / sales|年保底、去末尾小数零的费率字符串、销售额|
|returns_total / exclusions_total / net_sales|退货合计、排除合计、净销售额|
|breakpoint / percentage_rent / total_rent|自然起算点、提成租金、抵扣前年租金|
|advances_total / balance / refund|预付合计、应补、应退|
|declared_rent|申报年租金，未提供时为 null|
|alerts|无冲突为空数组，否则含一个对象，level 为 CRITICAL，code 为 RENT_CONFLICT，message 为中文提示|

## 资源索引

- `engine.py` 提供命令行、计算和报告。
- `test_engine.py` 验证数值边界、输入校验和退出码。
- `SKILL.md` 说明数据口径与示例。
