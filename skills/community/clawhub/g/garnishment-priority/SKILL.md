---
name: garnishment-priority
display_name: "薪资扣押顺位与保留额复核"
version: "1.0.0"
description: "Allocate a single pay period's attachable wages by priority and reconcile a proposed deduction."
description_zh: "按保留额和比例上限计算本期可扣额，逐项复核顺位、未清余额与到手薪资。"
---
# 薪资扣押顺位与保留额复核

适用于单人单期的扣款试算与发薪复核。保留额、比例上限、顺位及本期限额均为**拟议 / PENDING_POLICY_PARAM**，需由使用方确认。仅作辅助复核，不构成最终审计结论或扣款指令。不判定法律效力或法定顺位，不推算税费、利息或后续期间。

## 使用示例

在仓库根目录运行。必选且只能选一个输入来源，`--format` 可选 `json`（默认）或 `md`，可加 `--strict-exit`。用 `-h` 或 `--help` 查看帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --strict-exit
```

演示中拟扣 1700.00 元，核算为 1500.00 元，第一条命令返回 2，第二条返回 0。第三条命令使用以下 UTF-8 文件 `input.json`（允许 BOM）。

```json
{
  "D": "6000.00", "F": 4200, "r": 0.25,
  "claims": [
    {"id": "B", "priority": 2, "balance": 3000, "period_limit": 900},
    {"id": "A", "priority": 1, "balance": 800, "period_limit": 1000}
  ],
  "proposed_deduction": 1500
}
```

示例返回 0，无预警。可扣 1500.00 元，A 扣 800.00 元后结清，B 扣 700.00 元后余 2300.00 元，到手 4500.00 元。

## JSON 输入

根对象及每个明细对象均拒绝重复键、多余键和缺失必填键。数值接受普通十进制 JSON 数字或字符串，最多 128 字符，整数字段可带全零小数。禁止布尔值、指数、非有限值、空白及正号。负零归零。金额统一为非负元，须为整分的倍数。

|字段|约束|
|---|---|
|D、F|必填，可支配薪资、保留额|
|r|必填，比例上限，闭区间 [0,1]|
|claims|必填，非空数组，每项含以下四个必填字段|
|claims[].id|唯一脱敏字符串，区分大小写，1 至 64 个 ASCII 字母、数字、点、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|claims[].priority|唯一正整数，数值越小越优先，可跳号|
|claims[].balance、claims[].period_limit|期初余额、本期限额|
|proposed_deduction|可选，拟扣总额，仅用来比对|

## 规则与边界

以 Decimal 计算 `max(0, min(D-F, D*r))`，最后按 ROUND_HALF_UP 取到分，作为初始额度。依顺位逐项扣取余额、限额、剩余额度三者最小值，同步减少余额和额度。到手薪资等于 D 减合计扣款。

|条件|结果|
|---|---|
|D < F / D = F / D > F|零且 WARNING（BELOW_FLOOR） / 零且无此提示 / 取差额和比例上限金额的较小值|
|r = 0 / r = 1|可扣零 / 可扣超过保留额的部分|
|剩余额度小于 / 等于 / 大于余额与限额的较小值|部分满足 / 恰好用尽 / 余量留给后序|
|拟扣总额小于或大于核算值|CRITICAL（DEDUCTION_CONFLICT），仍展示核算结果|
|拟扣总额等于核算值或未提供|无总额冲突，未清余额本身不触发告警|
|并列顺位、比例越界、文件或输入无效|标准错误流报错，退出 1|

有效输入通常退出 0。启用 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARNING 或无提示仍退出 0。

## JSON 输出

全部字段始终存在。金额为两位小数字符串，比率为去尾零的普通十进制字符串。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议标记、辅助工具声明，均为字符串|
|D、F、r、proposed_deduction|规范化输入，未提供拟扣总额时该字段为 null|
|attachable_pay、total_deduction、remaining_pool、take_home_pay|可扣额、合计扣款、未用额度、到手薪资|
|claims|按顺位升序的数组，每项含 id、priority（JSON 整数）、balance、period_limit，以及 deduction（本项扣款）、outstanding（本项未清余额）、remaining_pool（本项扣后剩余额度）|
|alerts|提示数组，每项含字符串 level、code、message，无提示为空数组|

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库命令行引擎。
- `test_engine.py` 验证计算、校验、文档示例及退出码。
