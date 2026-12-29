---
name: debt-sculpting-cfads
display_name: "项目融资本金雕刻排程"
version: "1.0.0"
description: "Size debt service from CFADS and target DSCR, allocate interest first and report residual debt and interest gaps."
description_zh: "根据逐期可偿债现金流、目标覆盖倍数和期利率测算还本计划，识别欠息及尾款。"
---
# 项目融资本金雕刻排程

适用于项目融资方案试算、现金流压力复核及尾款识别。覆盖目标和预警规则均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须经人工复核，不构成最终审计意见。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下方示例保存为 UTF-8 文件 case.json。

```json
{
  "opening_debt": "1000.00",
  "periods": [
    {"period": 1, "cfads": 625, "target_dscr": "1.25", "rate": "0.02"},
    {"period": 2, "cfads": 750, "target_dscr": "1.25", "rate": "0.01"}
  ]
}
```

```text
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例首期偿债额度 500.00 元，付息 20.00 元，还本 480.00 元。次期付息 5.20 元，还本 520.00 元，结清且无预警，退出 0。
内置演示第 2 期缺息 8000.00 元，末期待偿本金 713500.00 元，严格模式退出 2。

--demo 与 --input <路径> 必选其一。--format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。
有效输入默认退出 0，添加 --strict-exit 后存在 CRITICAL 时退出 2，仅 WARNING 或无预警仍退出 0。
参数、文件或输入错误写入标准错误并退出 1，不生成排程。

## JSON 输入

所有字段必填，拒绝额外字段、重复键及空数组。数字可用 JSON 数值或十进制字符串，整数部分 1 至 30 位，最多 12 位小数。
仅接受 ASCII 数字、可选前导负号及小数点，负零归零。拒绝负值、布尔值、空白、控制字符、指数和非有限数。金额单位元，最多两位小数。

|位置|字段|含义|
|---|---|---|
|根对象|opening_debt|期初本金，可为零|
|根对象|periods|逐期对象数组|
|逐期|period|严格递增的正整数期号，允许跳号，不补期|
|逐期|cfads|当期可偿债现金流|
|逐期|target_dscr|正数，目标偿债覆盖倍数|
|逐期|rate|当期利率小数，0.02 表示 2%，不做年化换算|

## 规则与边界

使用 Decimal，计算精度 96 位。偿债额度为 cfads 除以 target_dscr，应付利息为期初本金乘以 rate，两者各按 ROUND_HALF_UP 舍入至分后分配。
先支付额度和应付利息中的较小值，再用剩余额度还本。期末本金等于期初本金减还本额，滚入下期。

|条件|处理|
|---|---|
|目标小于或等于零，期号重复或逆序|输入无效，停止计算|
|额度小于应付利息|差额为利息缺口，CRITICAL / INTEREST_GAP，还本为零|
|额度等于应付利息|无缺口，无还本|
|额度大于应付利息|还本最多为期初本金，结清后停止计息，保留后续行|
|最后一期本金余额大于零|WARNING / BALLOON，等于零时无尾款提示|

欠息仅汇总，不资本化、不跨期补付。剩余额度不结转。目标低于 1 时公式额度可能超过当期现金，须另行复核资金来源。
未模拟新增提款、费用、日计息或尾款再融资。

## JSON 输出

根对象包含以下字段。金额均为两位小数字符串，倍数和利率为去除末尾小数零的十进制字符串，期号为 JSON 整数。

- policy、disclaimer 分别为拟议标记及辅助工具声明。
- balloon、total_interest_gap 分别为末期待偿本金、各期利息缺口之和。
- alerts 为预警数组，无风险时为空。每项包含 level、code、period、message，分别为级别、规则代码、期号及中文提示。
- schedule 为逐期数组，字段见下表。Markdown 同步展示汇总、风险提示及逐期排程。

|逐期字段|依次对应|
|---|---|
|period, opening_debt, cfads|期号、期初本金、可偿债现金流|
|target_dscr, rate, service_capacity|目标倍数、期利率、偿债额度|
|interest_due, interest_paid, interest_gap|应付利息、已付利息、利息缺口|
|principal, debt_service, closing_debt|还本额、已付本息合计、期末本金|

## 资源索引

- engine.py 提供命令行入口、内置演示及两种报告。
- test_engine.py 提供边界、输入、文档示例及命令行回归测试。
