---
name: grant-deferred-release
display_name: "资产补助递延收益释放核算"
version: "1.0.0"
description: "Allocate asset grants across eligible depreciation and reconcile daily postings through disposal."
description_zh: "按剩余合格折旧分摊分批到账的资产补助，逐日核对已记释放并在处置时结清。"
---
# 资产补助递延收益释放核算

适用于单项资产的分批收款、期末释放复核和处置清账。仅作辅助核算，不构成最终审计结论。
使用者确认补助性质、折旧资格、日期与原始账簿完整性。工具不推断政策依据，不生成凭证。

## 使用示例

在技能目录运行，最后一条读取下方示例保存的 UTF-8 文件。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
`--strict-exit` 在存在 CRITICAL 时返回 2，否则返回 0。未启用时有效输入返回 0。
无效输入或参数返回 1，错误写入标准错误。内置演示处置少记 100.00 元，严格模式返回 2。

```json
{
  "as_of": "2025-02-28",
  "disposal_date": "2025-02-15",
  "receipts": [
    {"id": "R1", "date": "2025-01-10", "amount": "600.00"},
    {"id": "R2", "date": "2025-02-01", "amount": 100}
  ],
  "depreciation": [
    {"id": "D1", "date": "2025-01-31", "amount": 200},
    {"id": "D2", "date": "2025-02-28", "amount": 400}
  ],
  "posted": [
    {"id": "P1", "date": "2025-01-31", "amount": 200},
    {"id": "P2", "date": "2025-02-15", "amount": 500}
  ]
}
```

首期分摊 600 × 200 ÷ 600 = 200 元。第二笔到账后测算余额 500 元，处置日全部结清。
累计收款、应释放、已记均为 700.00 元，差额及两种余额为 0.00，严格模式返回 0。

## JSON 输入

根对象及明细仅接受下列字段，禁止重复键。日期均为有效的 YYYY-MM-DD。

|字段|约束|
|---|---|
|as_of|必填，历史核对截止日|
|disposal_date|可省略，实际处置日不得晚于截止日，不接受 null|
|receipts|非空收款数组，金额为正|
|depreciation|非空完整合格折旧计划，按日期严格递增，含未来及原计划中处置后的折旧|
|posted|必填已记释放数组，可为空，最早为首笔收款日|

每个数组至多一万条。收款和已记分别按日期非递减排列，不能晚于截止日或处置日。
每条均须含 `id`、`date`、`amount`。id 全局唯一，区分大小写，限 1 至 64 个 Unicode 字母数字、下划线、点或短横线。
amount 为非负十进制数或数字字符串（元），整数最多 24 位，小数最多两位。拒绝布尔值、指数、非有限数和空白，负零归零。

## 计算与边界

从零余额开始。每个事件日先按输入顺序逐笔加收款，再分摊，再处置，最后核对当日已记合计。
测算余额按应释放扣减，账面余额按已记扣减。错账不会改变测算基数。截止日与处置日取早，含当日。
每期分摊按 Decimal ROUND_HALF_UP 舍入到分，舍入后结转余额。未到期折旧仅参与分母。

|条件|处理|
|---|---|
|当日折旧为正|分摊 = 当日释放前测算余额 × 当日折旧 ÷ 含当日的剩余计划折旧|
|当日无折旧或为零|分摊为零，不做除法|
|折旧为负，或剩余计划为零且测算余额为正|拒绝输入，后者在当日处置可直接结清时例外|
|当日处置|分摊后全部测算余额转为处置结清额，不再执行后续计划|
|已记减应释放 < 0 / = 0 / > 0|分别为 CRITICAL 少记、无提示、CRITICAL 多记|

逐日差异阈值为 0.00 元（拟议 / PENDING_POLICY_PARAM）。缺少已记按零处理，跨日差异不抵消。
负账面余额保留以便复核。仅支持同一币种、完整历史和一次整体处置，不处理冲销、部分处置或日内时点差异。

## JSON 输出

金额均为两位小数字符串。Markdown 展示同一核算结果。

- 根字段 `title`、`policy`、`disclaimer` 为标题、拟议标记、辅助声明。`as_of` 为截止日，`disposal_date` 无处置时为 null。
- `receipts[]` 含 `id, date, amount, balance, book_balance, remaining_depreciation`，余额取每笔收款后、当日释放前。
- `totals` 含 `received, expected, posted, difference, balance, book_balance`，依次为累计收款、应释放、已记、已记减应释放、期末测算余额、期末账面余额。
- `ledger[]` 每个事件日包含上述六个同名字段（当日发生额和日末余额），另含 `date` 日期、`depreciation` 当日折旧、`remaining_depreciation` 含当日剩余折旧、`regular` 分摊、`residual` 处置结清。expected 为后二者之和。
- `alerts[]` 含 `level`（CRITICAL）、`date`、`code`（UNDER_POSTED 少记或 OVER_POSTED 多记）、`difference` 当日差额。核对一致时为空数组。

## 资源索引

- `engine.py` 提供 CLI、内置示例及核算逻辑。
- `test_engine.py` 提供边界和 CLI 回归测试。
- `SKILL.md` 提供输入约定、规则与示例。
