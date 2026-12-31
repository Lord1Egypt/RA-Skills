---
name: tax-wash-lot-basis
display_name: "亏损回购批次计税基础调整"
version: "1.0.0"
description: "Match loss sales to eligible replacement shares and reconcile lot basis."
description_zh: "按日期和编号分配合格回购股数，计算批次基础调增及未匹配亏损。"
---
# 亏损回购批次计税基础调整

适用于同一标的、同一币种、已确认回购资格的一组批次。仅供辅助测算，不构成最终审计结论或税务意见。
不判定资格、持有期、可抵扣性或适用法规。窗口与复核规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

从仓库根目录运行。将下方 JSON 保存为 input.json。

```json
{
  "window_days": 2,
  "sales": [
    {"id": "S1", "date": "2026-05-10", "shares": 10, "unit_loss": "1.25"}
  ],
  "replacements": [
    {"id": "B1", "date": "2026-05-08", "shares": 6, "cost": "90"}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

首例匹配 6 股，匹配亏损 7.50，未匹配亏损 5.00，调整后总基础 97.50，严格模式返回 2。

- `--demo` 与 `--input <path.json>` 必选其一。文件为 UTF-8，可带 BOM。
- `--format json|md` 默认 md。使用 `-h` 或 `--help` 查看帮助。
- 成功返回 0。加 `--strict-exit` 后有 CRITICAL 返回 2。输入或参数错误返回 1，错误写入标准错误流。

## 输入

仅接受示例中的字段，全部必填，拒绝重复键。数值可用 JSON 数字或普通十进制字符串，整数部分必填，可有负号和小数部分，各部分最多 60 位 ASCII 数字。拒绝布尔值、指数、非有限数及空白。负零归零。

|字段|约束|
|---|---|
|window_days|非负整数天数，允许 2.0，无默认值|
|sales|非空数组，每项 id、date、shares、unit_loss（每股亏损金额，非负）|
|replacements|合格回购数组，可空，每项 id、date、shares、cost（整批原总成本，非负）|
|id|全局唯一的非空可打印字符串，区分大小写，无首尾空白|
|date|有效公历日期 YYYY-MM-DD|
|shares|正股数，可含小数|

## 分配与边界

两组分别按日期升序、同日按 ID 的 Unicode 码点字典序升序。依次取卖出剩余股数与回购未用股数的较小值，扣除双方股数。每笔匹配亏损等于分配股数乘卖出每股亏损，累加到对应回购原总成本。未匹配亏损按剩余卖出股数乘每股亏损计算。

|条件|结果|
|---|---|
|买卖日期差绝对值小于或等于窗口|可匹配，零天仅同日|
|日期差绝对值大于窗口|跳过该组合|
|每股亏损为零|不消耗回购股数|
|卖出批次匹配亏损精确值大于零|每批一条 CRITICAL，提示复核，即使显示为 0.00|
|仅有未匹配亏损|无预警|

## JSON 输出

顶层对象的标量均为字符串。股数和窗口去掉小数末尾零。金额仅在输出时逐项 ROUND_HALF_UP 保留两位，汇总取自未舍入值，可能与显示明细相加有尾差。

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议标记、辅助工具声明|
|window_days、matched_loss、unmatched_loss|窗口天数、匹配及未匹配亏损总额|
|sales[]|id、date、shares、matched_shares、unmatched_shares、matched_loss、unmatched_loss|
|matches[]|sale_id、replacement_id、shares、loss（该笔匹配亏损）|
|replacements[]|id、date、shares、unused_shares、cost、basis_increase（调增）、adjusted_basis（调整后总基础）|
|alerts[]|level（CRITICAL）、sale_id、message|

数组元素均为对象，值均为字符串。无匹配或无提示时对应数组为空。

## 资源索引

- `engine.py` 为 Python 3.10+ 标准库命令行引擎。
- `test_engine.py` 包含边界、分配和命令行测试。
- `SKILL.md` 为输入输出契约与示例。
