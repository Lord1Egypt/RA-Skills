---
name: foreign-tax-credit-baskets
display_name: "境外税额分组抵免限额测算"
version: "1.0.0"
description: "Compute separate foreign tax credit limits and block aggregate credits above pre-credit tax."
description_zh: "按组汇总境外净所得，测算抵免限额、未用税额与境内剩余应纳税额。"
---
# 境外税额分组抵免限额测算

适用于同一期间、统一币种（元）的分组试算与超额复核。仅供辅助测算，不构成最终审计结论或申报依据。
分组口径、限额规则、舍入与阻断处理均为拟议 / PENDING_POLICY_PARAM。
调用方确认所得范围与税额资格。工具不核验凭证、不换汇、不判断结转资格，也不根据境外所得反推全球所得。

## 使用示例

在仓库根目录执行。使用 Python 3.10+，无需安装依赖。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
`-h` 或 `--help` 显示帮助。正常与仅预警返回 0，参数或输入错误向标准错误输出提示并返回 1。
阻断时仍输出报告，带 `--strict-exit` 返回 2，否则返回 0。内置演示候选合计 22000，超过 T 20000。

将以下内容保存为 input.json。

```json
{
  "G": "100000",
  "T": 20000,
  "baskets": [
    {"id": "甲", "incomes": [35000, -5000], "eligible_tax": "7200"},
    {"id": "乙", "incomes": [20000], "eligible_tax": 2500}
  ]
}
```

甲组限额 6000，乙组限额 4000。乙组剩余额度不能用于甲组。合计抵免 8500，未用 1200，境内剩余应纳税额 11500，仅预警。

## JSON 输入

UTF-8（可带 BOM）。字段全部必填，拒绝多余字段与重复键。金额为 JSON 数字或同形字符串，
普通十进制整数部分 1 至 30 位，无多余前导零，可带 1 至 2 位小数。拒绝科学计数、正号、空白、布尔及非有限值。负零归零。

|路径|类型及约束|
|---|---|
|G|全球所得金额，严格大于零|
|T|抵免前税额，非负金额|
|baskets|非空对象数组，按输入顺序处理|
|baskets[].id|唯一字符串，区分大小写，1 至 64 个字符，限 ASCII 字母、数字、下划线、短横线及 U+4E00 至 U+9FFF 汉字|
|baskets[].incomes|非空金额数组，允许负数表示损失|
|baskets[].eligible_tax|该组合格税额合计，非负金额|

## 规则与边界

组内净所得 I 为 incomes 之和。逐组以 Decimal 计算 T × max(I, 0) / G，按 ROUND_HALF_UP 取至分得到限额。
候选抵免为合格税额与本组限额的较小值。各组独立，不跨组调剂。

|条件|结果|
|---|---|
|G ≤ 0 或 T < 0|输入无效|
|I < 0、I = 0 或 T = 0|本组限额为零|
|合格税额低于或等于限额|全额进入候选，无本组预警|
|合格税额高于限额|候选取限额，WARNING / ABOVE_CEILING|
|候选合计低于或等于 T|按候选抵免，等于 T 时境内剩余为零|
|候选合计高于 T|CRITICAL / TOTAL_ABOVE_T，整批阻断，各组抵免为零，全部合格税额未用，境内剩余为 T|

## JSON 输出

根对象字段如下。金额均为普通十进制字符串，省略多余小数零。

|字段|含义|
|---|---|
|title, policy, disclaimer|标题、拟议标记及辅助工具声明，均为字符串|
|G, T|输入金额|
|blocked|是否整批阻断，布尔值|
|baskets|分组结果对象数组|
|candidate_credit, credit, unused_tax|候选、抵免、未用税额的各组合计|
|residual_domestic_liability|抵免前税额减抵免合计|
|alerts|提示对象数组，无提示为空数组；每项含字符串 level、code、message，级别与代码见边界表|

每个分组结果含字符串 id，以及金额 net_income（净所得）、eligible_tax（合格税额）、ceiling（限额）、
candidate_credit（候选抵免）、credit（阻断判断后的抵免）、unused_tax（合格税额减抵免）。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示和报告。
- `test_engine.py` 提供边界、示例及独立进程测试。
