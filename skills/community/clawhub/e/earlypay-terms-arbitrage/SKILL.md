---
name: earlypay-terms-arbitrage
display_name: "提前付款折扣与授信成本比选"
version: "1.0.0"
description: "Rank alternative supplier payment dates by discount less borrowing costs under a credit limit."
description_zh: "按离线日历推导可付款日，比较折扣年化收益与授信成本，列示额度缺口。"
---
# 提前付款折扣与授信成本比选

用于采购结算、应付账款排期及短期授信比选。仅为离线辅助测算工具，须由专业人员复核，不构成最终审计结论或付款指令。
**全部日历、规则、阈值和示例参数均为拟议 / PENDING_POLICY_PARAM**，请按合同、资金安排与实际结算日历核对。

## 使用示例

在仓库根目录运行。以下 JSON 可保存为 `input.json`。

```json
{
  "invoice_date": "2026-06-01",
  "amount": "1000.00",
  "net_days": 30,
  "holidays": [],
  "workdays": [],
  "available_funding": 900,
  "annual_rate_pct": "10",
  "fee": 2,
  "year_days": 360,
  "windows": [
    {"id": "A", "start_day": 10, "end_day": 10, "discount_pct": 10}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例输入的最佳付款日为 2026-06-11，到期日为 2026-07-01。提前 20 天，折扣 100.00 元，实付 900.00 元，折扣年化 200.0000%，利息 5.00 元，扣费后净收益 93.00 元，退出 0。
内置演示另含额度不足及无工作日窗口，严格模式退出 2。

- `--demo` 与 `--input <路径>` 必选其一。路径为 `-` 时读取标准输入。接受 UTF-8，可带 BOM。
- `--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 默认有效输入退出 0。指定 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARNING 或无提示仍退出 0。参数、文件或输入错误写入标准错误并退出 1。

## 输入 JSON

所有字段必填，拒绝额外字段和重复键。字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码得到的控制字符。
数值接受 JSON 数字或十进制字符串，最长 64 字符，整数部分必需，小数点后须有数字。两种写法均拒绝指数表示法。拒绝布尔值、非有限数和空白填充。负零归零。
日期均为有效 YYYY-MM-DD。金额单位元，范围 0 至 10^18，最多两位小数。百分数最多六位小数，10 表示 10%。

|字段|类型与约束|
|---|---|
|invoice_date|开票日期字符串，作为第 0 日|
|amount|正票面金额|
|net_days|原账期，整数 1 至 3660 个自然日|
|holidays / workdays|休息日 / 补班日字符串数组，分别去重后数量必须不变，两组不得相交|
|available_funding|可用授信本金上限，金额|
|annual_rate_pct|借款单利年利率，0 至 1000，百分数|
|fee|提前付款单笔固定费用，金额，另付且不占用本金额度|
|year_days|整数年基数，360、365 或 366|
|windows|非空对象数组，按起始日升序，相邻窗口不可重叠|
|windows[].id|区分大小写的唯一字符串，1 至 48 个 ASCII 字母、数字、下划线或短横线|
|windows[].start_day / end_day|整数自然日偏移，0 ≤ start_day ≤ end_day < net_days，含两端|
|windows[].discount_pct|折扣百分数，严格介于 0 和 100，舍入后折扣额和本金均须为正|

## 计算与边界

默认周一至周五工作，休息日关闭，补班日开放。原到期日为开票日加原账期，遇休息日顺延至工作日。窗口只枚举范围内的工作日，不顺延窗口。日期溢出视为输入错误。
以下计算使用 Decimal，金额按分 ROUND_HALF_UP，年化百分数同法保留四位小数。

1. 折扣额 = 票面金额 × 折扣百分数 ÷ 100，先舍入。实付本金 = 票面金额 − 折扣额。
2. 提前天数 = 调整后到期日 − 付款日，计自然日。折扣年化百分数 = 折扣额 × 年基数 × 100 ÷ (实付本金 × 提前天数)。
3. 利息 = 实付本金 × 年利率百分数 × 提前天数 ÷ (年基数 × 100)，舍入。净收益 = 折扣额 − 利息 − 单笔费用。
4. 缺口 = max(本金 − 可用授信, 0)。额度内按净收益降序，同收益优先较晚日期。到期付款作为零收益基准。

|条件|处理|
|---|---|
|本金 < 或 = 额度|参与排名|
|本金 > 额度|排除该窗口工作日，按窗口报 CRITICAL FUNDING_GAP，即使其他窗口可行|
|窗口无工作日|仅报 WARNING NO_WORKDAY|
|额度内最高净收益 > 0|返回首名日期|
|额度内最高净收益 = 0 或 < 0|WARNING NO_GAIN，不选提前付款|
|无额度内方案|不选提前付款，不另报 NO_GAIN|

## 输出格式

Markdown 报告列出测算参数、最佳付款日、风险提示、额度内排名和额度不足的方案。两张表及风险提示中的窗口 ID 均用行内代码显示，保留 `A` 与 `__A__` 的字面区别。整体提示标为“整体”。JSON 中的窗口 ID 原样输出，不附加反引号。

### 输出 JSON

- 顶层字符串 `skill_id`、`title`、`policy`、`disclaimer` 标明技能、拟议状态与复核提示。
- `invoice_date`、`nominal_due`、`due_date` 为开票、原到期、调整后到期日期字符串。`amount`、`available_funding`、`annual_rate_pct`、`fee`、`year_days` 回显参数。
- `ranked` 为额度内数组，`excluded` 为超额数组（付款日升序）。两者每行均含窗口 `id`、付款日 `payment_date`、提前天数 `days_advanced`、折扣率 `discount_pct`、折扣额 `discount`、实付本金 `principal`、折扣年化百分数 `annualized_pct`、利息 `interest`、净收益 `net_benefit`、缺口 `funding_gap`。
- `best_date` 为最佳正收益付款日字符串，无则 null。`alerts` 为对象数组，含字符串 `level`、`code`、`message` 及窗口 `id`（整体提示为 null）。
- 天数为 JSON 整数。金额为两位小数字符串，年化为四位小数字符串，其余百分数为去尾零字符串。

仅比较单张发票互斥方案，假定全额借入本金且额度恒定。不考虑多票占用、复利、税费、部分付款或实际到账时点。

## 资源索引

- `engine.py` 离线命令行引擎与内置演示
- `test_engine.py` 标准库单元测试及进程内命令行验证

在仓库根目录任选以下命令单独验证本技能。测试在当前 Python 进程内运行脚本入口，捕获标准输出、标准错误和退出码，不启动子进程。

```bash
python -X utf8 -m unittest discover -s 270_earlypay_terms_arbitrage -p "test_*.py" -v
python -X utf8 270_earlypay_terms_arbitrage/test_engine.py -v
```
