---
name: bid-preference-reversal
display_name: "采购评审价格优惠逆转测算"
version: "1.0.0"
description: "Rank admitted bids after eligible price discounts and calculate break-even fractions without changing payables."
description_zh: "对已准入报价模拟价格优惠，核对并列、首位逆转、平价优惠率及原应付金额。"
---
# 采购评审价格优惠逆转测算

适用于已完成准入筛选、按评审价从低到高比较的场景。优惠参数统一标记为 **拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，须人工复核资格、优惠规则及结果，不构成最终审计或定标意见。
不核验政策依据、准入或资格，不处理综合评分、并列裁决或合同结算。

## 使用示例

在仓库根目录运行，Python 3.10+，仅使用标准库。将以下示例保存为 `input.json`。

```json
{
  "bids": [
    {"id": "A", "price": "90.00", "eligible": false, "discount": 0},
    {"id": "B", "price": 100, "eligible": true, "discount": "0.11"}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件中 B 的平价优惠率为 0.100000000000000000，评审价 89.00 元，升至第一，应付仍为 100.00 元，合计 190.00 元，退出 0。
内置演示另含零报价和未生效优惠，严格模式退出 2。

- `--demo` 与 `--input <path.json>` 必选其一。文件使用 UTF-8，可带 BOM。
- `--format json|md` 默认 md，报告写入标准输出。`-h` 或 `--help` 显示帮助。
- 输入或参数错误向标准错误输出提示并退出 1。有效输入默认退出 0，加 `--strict-exit` 后存在 CRITICAL 时退出 2，仅 WARN 仍退出 0。

## 输入结构

根对象仅有必填的非空数组 `bids`，每项均为已准入报价对象，且仅含以下四个必填字段。拒绝重复键。

|字段|类型与范围|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 位，限 ASCII 字母、数字、下划线、连字符及 U+4E00 至 U+9FFF 汉字|
|price|非负报价，元，最多 2 位小数|
|eligible|JSON 布尔值，表示是否有优惠资格|
|discount|填报优惠率，闭区间 [0,1]，最多 18 位小数，0.1 表示 10%|

数值接受普通十进制 JSON 数字或字符串，整数部分最多 30 位 ASCII 数字，可带负号表示负零。
拒绝布尔数值、空白、控制字符、指数、非有限数和百分号。负零统一按零处理。

## 规则与边界

有资格时生效率等于填报率，无资格时为零。评审价 = 原报价 × (1 − 生效率)。
原报价与精确评审价分别升序排名，并列按输入顺序展示，采用 1、1、3 名次。
令 L 为原最低报价，P 为本行正报价，理论平价优惠率 t = 1 − L/P，所有正报价均展示该值，不代表实际享有资格。

|条件|处理|
|---|---|
|生效率 < t|评审价高于 L|
|生效率 = t|评审价等于 L|
|生效率 > t|评审价低于 L，仍须比较其他折后报价|
|原第一名中至少一项仍并列或独占评审第一|首位未逆转，否则逆转|
|P = 0|CRITICAL / ZERO_BID，保留排名，平价优惠率为 null|
|无资格且填报率 > 0|WARN / IGNORED_DISCOUNT，忽略优惠|
|有资格且填报率 = 1|评审价为零，正报价不触发零报价告警|

## JSON 输出结构

|根字段|类型与含义|
|---|---|
|skill_id|字符串，固定为 413_bid_preference_reversal|
|policy、disclaimer|字符串，分别为拟议参数标记和辅助测算声明|
|raw_min、payable_total|金额字符串，原最低报价和全部原报价之和，合计仅供核对，不能视作成交总额|
|reversal|布尔值，原第一名全部失去首位时为 true|
|ranking|按评审价排列的对象数组，字段见下表|
|alerts|按输入顺序列出的对象数组，无告警时为空。每项含字符串 level、code、id、message，依次为等级、代码、代号、中文说明|

|ranking 项字段|类型与含义|
|---|---|
|id、eligible|原代号字符串、资格布尔值|
|price、payable|金额字符串，原报价及保持不变的应付金额|
|discount、applied_discount|十进制字符串，填报率与生效率|
|evaluation、evaluation_exact|评审金额字符串、未舍入的精确十进制字符串|
|raw_rank、rank|整数，原名次、评审名次|
|tie_discount|18 位小数的平价优惠率字符串，零报价为 null|

金额显示两位小数，平价优惠率显示 18 位小数，均用 ROUND_HALF_UP。排名和逆转判断使用未舍入金额。
精确评审价及填报率、生效率去除多余小数零。平价率显示近似值不能用于反推精确并列。

## 资源索引

- `engine.py` 提供命令行、演示数据及报告。
- `test_engine.py` 提供边界、输入校验及 CLI 回归测试。
