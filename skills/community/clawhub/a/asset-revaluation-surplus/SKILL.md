---
name: asset-revaluation-surplus
display_name: "固定资产重估盈余转回核算"
version: "1.0.0"
description: "Allocate asset revaluation gains and losses and reconcile closing surplus and unreversed expense by asset."
description_zh: "按单项资产分配重估差额，核对费用转回、盈余冲减与期末余额。"
---
# 固定资产重估盈余转回核算

用于复核同一时点、同一币种的脱敏资产清单。仅作核算辅助工具，不构成最终审计结论或入账依据。
不判断重估适用性，不核实评估依据，不处理税费、折旧或处置。政策参数标记为拟议 / PENDING_POLICY_PARAM，未设置业务预警阈值。

## 使用示例

在技能目录中用 Python 3.10+ 运行。将下列内容保存为 UTF-8 文件 `assets.json`（允许 BOM）。

```json
{
  "assets": [
    {"asset_id":"设备-A","carrying_value":80000,"appraisal":"92000.00","existing_surplus":0,"unreversed_expense":5000},
    {"asset_id":"设备-B","carrying_value":60000,"appraisal":51000,"existing_surplus":4000,"unreversed_expense":0}
  ]
}
```

```bash
python -X utf8 engine.py --input assets.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件返回 0。A 转回费用 5000.00，期末盈余 7000.00。B 冲减盈余 4000.00，期末未转回费用 5000.00。合计重估差额 3000.00。
演示另含期初余额冲突的设备-C，后两条命令分别返回 0、2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
正常输出返回 0，开启 `--strict-exit` 且存在 CRITICAL 时返回 2，仍输出报告。
参数、文件、JSON 或输入字段无效时整批拒绝，错误写入标准错误并返回 1。

## 输入

根对象只含非空数组 `assets`。每项必须恰有以下五个字段。禁止重复键。

|字段|含义|
|---|---|
|asset_id|区分大小写的唯一字符串，1 至 80 个 Unicode 字母数字、下划线、点或短横线|
|carrying_value|重估前账面价值|
|appraisal|评估值|
|existing_surplus|该资产期初重估盈余 S|
|unreversed_expense|该资产期初尚未转回的费用 E|

四项金额单位为元，接受非负 JSON 数字或十进制字符串。整数部分 1 至 40 位 ASCII 数字，可带小数点和 1 至 20 位小数。
负零按零处理。禁止空白、正号、指数、非有限数和布尔值。位数限制仅用于输入校验。

## 规则与边界

差额 D = 评估值 − 账面价值。先检查 S 与 E，二者同时为正时拒绝该项并报告冲突。逐项核算，不跨资产抵销。

|条件|费用转回|新增盈余|冲减盈余|新增费用|
|---|---:|---:|---:|---:|
|0 < D < E|D|0|0|0|
|D = E > 0|E|0|0|0|
|D > E|E|D − E|0|0|
|D = 0|0|0|0|0|
|0 < −D < S|0|0|−D|0|
|−D = S > 0|0|0|S|0|
|−D > S|0|0|S|−D − S|

期末盈余 = S + 新增盈余 − 冲减盈余。期末未转回费用 = E + 新增费用 − 费用转回。
逐项校验两者非负、至少一项为零，且盈余变动减费用余额变动等于 D。

## JSON 输出

- `policy` 为 `拟议 / PENDING_POLICY_PARAM`，`disclaimer` 为辅助工具声明。
- `assets` 按输入顺序保留通过检查的明细，含原五字段以及下表七项。
- `totals` 汇总有效明细的全部十一项金额，不含编号。无有效明细时为 null。
- `alerts` 为冲突数组，无冲突时为空。每项含 `asset_id`、`level`（CRITICAL）、`code`（POOL_CONFLICT）和中文说明 `message`。

|字段|含义|
|---|---|
|revaluation|有符号差额 D|
|expense_recovery|费用转回|
|surplus_added|新增盈余|
|surplus_used|冲减盈余|
|expense_added|新增费用|
|closing_surplus|期末盈余|
|closing_unreversed_expense|期末未转回费用|

金额均为两位小数字符串。Decimal 原值计算、汇总和勾稽，输出时逐项 ROUND_HALF_UP，显示值可能存在尾差。Markdown 展示相同口径的冲突和有效明细。

## 资源索引

- `engine.py` 提供命令行、核算和报告。
- `test_engine.py` 覆盖分配边界、输入校验、文档示例和退出码。
