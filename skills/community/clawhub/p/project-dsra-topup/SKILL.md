---
name: project-dsra-topup
display_name: "偿债准备金滚动补足测算"
version: "1.0.0"
description: "Calculate forward debt service, reserve releases, capped deposits and the first uncovered window."
description_zh: "按测算日滚动核对偿债准备金，计算释放、补足和剩余缺口。"
---
# 偿债准备金滚动补足测算

适用于已有偿债计划、准备金期初余额和各测算日缴存额度的资金安排复核。
前瞻月数及覆盖规则均为拟议 / PENDING_POLICY_PARAM，须按项目约定核实。
仅作辅助测算，不构成最终审计结论或资金划拨指令。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

必选且互斥的输入源为 `--demo` 和 `--input <path.json>`。可选 `--format json|md`，默认 json。
成功默认退出 0。添加 `--strict-exit` 后任一窗口 CRITICAL 退出 2，全覆盖退出 0。
参数或输入无效时向标准错误输出提示，退出 1。演示包含释放、缺口和恢复，严格模式退出 2。

下列 input.json 示例严格模式退出 0。

```json
{
  "opening_cash": "80",
  "lookahead_months": 1,
  "horizon_end": "2028-03-29",
  "debt_service": [
    {"date": "2028-02-29", "amount": "100"},
    {"date": "2028-03-29", "amount": "60"}
  ],
  "reviews": [
    {"date": "2028-01-31", "available_deposit": 20},
    {"date": "2028-02-29", "available_deposit": 0}
  ]
}
```

首期补足 20.00，期末 100.00。次期释放 40.00，期末 60.00。两期均为 OK。

## 输入约束

UTF-8 JSON 对象，可带 BOM。所有字段必填，拒绝重复键和额外字段。
金额单位为元，数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 40 位，
可带 1 至 18 位小数。仅接受非负值，负零归零。拒绝布尔值、指数、非有限数、空白及控制字符。
日期均为有效的 YYYY-MM-DD。两表分别以 date 为唯一标识，严格递增，跨表可同日。

|字段|含义|
|---|---|
|opening_cash|首个测算日调整前准备金|
|lookahead_months|正整数月数，允许 1.0 这类整数值，截止日不得超过 9999 年|
|horizon_end|调用方声明偿债计划完整覆盖的最后一天，不得早于末期截止日|
|debt_service|数组，每项仅有 date 和 amount，表示当日应偿本金及利息合计。日期在首个测算日至 horizon_end 之间，含两端|
|reviews|非空数组，每项仅有 date 和 available_deposit，表示测算日及当期可追加缴存上限|

## 滚动规则与边界

从每个测算日直接加前瞻月数，目标月无对应日则取月末。
计划允许稀疏记录，未列日期视为无付款，空偿债数组表示全期无付款。工具无法验证漏报。

|条件|处理|
|---|---|
|付款日 ≤ 测算日或付款日 > 截止日|排除|
|测算日 < 付款日 ≤ 截止日|计入本期目标，重叠窗口各自计入|
|期初 > 目标|释放超额部分|
|期初 = 目标|无动作|
|期初 < 目标|补足额取差额和当期可缴存额的较小值|
|期末 < 目标|剩余缺口为目标减期末，标记 CRITICAL，继续滚动|
|期末 = 目标|标记 OK|

期末等于期初减释放加补足，作为下期初值。额度不结转，释放款不回补额度。
假设偿债由其他资金支付，准备金仅作覆盖测算，不模拟实际提款、利息或测算日之间的变动。

## 输出字段

JSON 顶层包含 title（标题）、policy（拟议标记）、disclaimer（辅助说明）、
lookahead_months（整数）、horizon_end（计划末日）、status（任一期 CRITICAL 则为 CRITICAL，否则 OK）、
first_uncovered（首个未覆盖窗口的测算日，全覆盖为 null）、windows（按测算日排列的明细数组）。

每项包含 date（测算日）、end（截止日）、opening（期初）、target（目标）、
available_deposit（可缴存）、release（释放）、top_up（补足）、closing（期末）、
shortfall（缺口）、status（OK 或 CRITICAL）。日期和状态为字符串。
金额仅在输出时按 ROUND_HALF_UP 保留两位并输出字符串，明细独立舍入可能有尾差。
正缺口即使显示 0.00 仍为 CRITICAL。Markdown 展示同一测算的中文摘要和明细表。

## 资源索引

- `engine.py` 提供命令行、演示和测算逻辑。
- `test_engine.py` 包含边界、输入校验、文档示例及命令行测试。
