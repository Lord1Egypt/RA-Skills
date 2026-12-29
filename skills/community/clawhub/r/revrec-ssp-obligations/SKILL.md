---
name: revrec-ssp-obligations
display_name: "履约义务分摊与收入确认"
version: "1.0.0"
description: "Allocate consideration by relative standalone selling prices and reconcile delivery or daily service revenue offline."
description_zh: "多元素销售按相对单独售价分摊对价，按交付或服务日确认收入，逐期勾稽并核对末期账面金额。"
---
# 履约义务分摊与收入确认

适用于组合销售分摊、结账试算和账面差异排查。仅供辅助测算，须由专业人员复核，不构成最终审计结论。
全部分摊、确认规则与差异阈值均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录运行，Python 3.10+，仅标准库，离线处理。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "consideration": "90.01",
  "cutoffs": ["2026-04-01", "2026-04-03"],
  "obligations": [
    {"id": "A", "ssp": 60, "method": "delivery", "delivery_date": "2026-04-02", "booked_revenue": "54.01"},
    {"id": "B", "ssp": "40", "method": "service", "start": "2026-04-01", "end": "2026-04-03"}
  ]
}
```

A 分得 54.01，B 分得 36.00。两期本期收入依次为 12.00、78.01，末期累计 90.01，未确认 0.00，无预警。

- 必选且互斥 `--demo` 或 `--input <路径>`，路径为 `-` 时读取标准输入。UTF-8 可含 BOM。
- `--format json|md` 默认 md。校验和测算完成后，报告以 UTF-8 写入标准输出。输入错误写标准错误，退出 1，不输出部分报告。
- 默认有效输入退出 0。加 `--strict-exit` 后有 CRITICAL 退出 2（内置演示含冲突和警告），仅 WARN 或无预警退出 0。

## 输入 JSON

根对象及义务对象禁止重复键或额外字段。除标为可选的字段外均必填。
字段名和字符串值均拒绝控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的控制字符。
义务数 × 截止日数最多为 100000，超限时在分摊前报输入错误并退出 1。

|字段|类型及约束|
|---|---|
|consideration|非负交易对价，金额均用元|
|cutoffs|非空日期数组，严格递增，日期均为有效 YYYY-MM-DD|
|obligations|非空义务对象数组|
|id|唯一且区分大小写，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|ssp|严格正的整项单独售价|
|method|delivery 或 service|
|delivery_date|仅 delivery 必填，交付日期或 null（待核实）|
|start、end|仅 service 必填，起止日期，允许同日，禁止倒序|
|booked_revenue|可选，非负金额，该义务截至最后截止日的账面累计收入|

金额可为 JSON 数字或普通十进制字符串，使用 ASCII 数字，整数部分 1 至 24 位，无多余前导零，小数可省略或为 1 至 2 位。
负零归零。两种写法均禁止科学计数法（e 或 E）。拒绝布尔值、非有限数、正号和金额字符串中的空白。

## 规则与边界

金额使用 Decimal 和 ROUND_HALF_UP 到分。初分额为对价乘各项 SSP 再除以 SSP 合计后舍入。
尾差为对价减初分合计，按精确份额减初分额排序，同差按 ID 的 Unicode 码点升序优先，每项至多调整一分。

|条件|处理|
|---|---|
|尾差小于、等于、大于零|从误差最小项起扣分、保持、从误差最大项起加分|
|截止日早于、等于、晚于交付日|累计为零、全额、全额。未来交付日可用于计划|
|交付日为 null|累计为零，WARN / DELIVERY_PENDING|
|服务开始前、区间内、结束后|累计为零、按已过日数占总日数确认、全额。含首尾及截止日|
|账面减末期测算小于、等于、大于零|负差和正差均报 CRITICAL / BOOKED_CONFLICT，零差不报。缺账面值跳过|

首期从零累计起算，后续本期收入为相邻已舍入累计之差。每期累计收入加未确认对价等于分摊合计及交易对价。

## 输出 Markdown（默认）

报告列出风险提示、分摊与末期核对表、收入确认计划表。提示和两张表中的义务 ID 均用行内代码原样显示，
例如 `__合计__` 保留下划线，`合计` 也可作为义务 ID。收入确认计划中每个截止日仅有一行加粗的**合计**。
缺失的账面金额、差异和不适用的天数显示为“—”。

## 输出 JSON

金额均为两位小数字符串，天数为整数。日期格式同输入。

- 根对象含 policy、disclaimer（规则标记和免责声明）、consideration、total_ssp（单独售价总额）、allocated（分摊合计）、obligations、periods、alerts。
- obligations 按 ID 升序，保留适用输入字段，缺省 booked_revenue 输出 null。增加 adjustment（带符号尾差调整）、allocated（调整后金额）、variance（账面减末期累计，未核对为 null）。仅服务项增加 total_days。
- periods 按截止日依次输出 cutoff、revenue（本期）、cumulative（累计）、unrecognized（未确认）、details（明细数组）。明细含 id、elapsed_days（交付项为 null）、revenue、cumulative、unrecognized。
- alerts 为数组，每条含 id、level、code、message，等级及代码见边界表。

## 限制

使用单一币种和固定对价。义务识别、售价依据、交付证据及均匀服务假设均由使用方核实。未模拟合同变更、退款、税费或融资影响。

程序一次读入完整输入，测算时在内存中保留全部逐期明细。每个截止日为每项义务生成一条明细，两种格式共用上述容量上限。
例如 500 项义务 × 200 个截止日恰好达到上限，合计行不占明细额度。命令行逐行输出 Markdown、分块输出 JSON，
无需在内存中拼接整份报告文本。明细上限不限制输入字节数，运行时仍须为输入和测算结果预留足够内存。

## 资源索引

- `engine.py` 离线 CLI、演示及报告。
- `test_engine.py` 标准库单元测试，在同一进程内验证命令行输出和退出码。
