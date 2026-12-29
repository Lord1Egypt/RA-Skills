---
name: prc-cit-rd-superdeduct-calc
display_name: "中国企业所得税研发费用加计扣除（10%/100% 红线）、小微优惠断崖与亏损弥补核算器"
version: "1.0.0"
description: "Model annual corporate income tax, R&D deductions, expense limits and FIFO loss relief."
description_zh: "按年度测算研发加计扣除、费用调增、亏损弥补及小型微利企业所得门槛影响。"
---
# 企业所得税年度辅助测算

适用于年度汇算前复核、研发归集和税率情景比较。全部税率、期限、资格门槛与限额均为**拟议 / PENDING_POLICY_PARAM**。
仅供企业所得税辅助测算，不用于正式申报，不构成最终审计结论。请自行核验适用年度、资格及凭证。

## 使用示例

在技能目录运行，输入源二选一。`--format` 取 `md`（默认）或 `json`。
正常及仅 WARN 返回 0，启用 `--strict-exit` 时有 CRITICAL 返回 2。参数或输入无效返回 1，错误写入 stderr。
`-h` 或 `--help` 查看帮助。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

将以下内容保存为 UTF-8 的 input.json。示例加计扣除 1296000.00 元，调增 10000.00 元，
弥补 110000.00 元后所得 3000000.00 元，税额 150000.00 元，严格模式返回 0。

```json
{
  "year": 2026, "book_profit": "4396000.00",
  "headcount": 300, "assets": 50000000,
  "high_tech": false, "small_industry_ok": true,
  "rd": {
    "personnel": 500000, "inputs": 200000, "depreciation": 100000,
    "amortization": 50000, "design_trial": 50000, "other": 100000,
    "entrusted_domestic": 100000, "rate_pct": 120
  },
  "expenses": {
    "revenue": 10000000, "wages": 2000000, "entertainment": 25000,
    "advertising": 200000, "welfare": 180000
  },
  "losses": [{"id": "L1", "year": 2021, "years": 5, "balance": 110000}]
}
```

## 输入约定

各对象字段与上例完全一致，全部必填，拒绝重名及额外字段。金额为元，可用普通十进制数或字符串，
整数部分 1 至 18 位，最多两位小数，禁用指数和非有限值。仅 book_profit 可负，负零归零。
整数参数须为 JSON 整数，布尔值仅用于资格开关。

- year 为四位年度。book_profit 为已列支各项普通费用、尚未计入加计扣除和本模型调增的利润总额。
- headcount 为非负整数人数（最多九位），assets 为资产总额，均由调用方按适用口径预先核定。
  high_tech 表示高新资格，small_industry_ok 表示已满足小型微利行业等非数值条件。
- rd 为年度合格支出。personnel、inputs、depreciation、amortization、design_trial 依次为人员、
  直接投入、折旧、无形资产摊销、设计试验。other 为其他相关费用，entrusted_domestic 为单列境内委托额，
  禁止与前六项重复。rate_pct 为已核定的加计比例整数 100 或 120。
- expenses 含收入基数 revenue、工资基数 wages、业务招待费 entertainment、广告费 advertising、福利费 welfare。
- losses 为空数组或按亏损年度 year 严格递增的历史余额表，每年一条，须早于本年。
  id 为唯一脱敏编号（英文字母开头，限英文字母、数字和短横线，共 1 至 32 位），
  years 为整数 5 或 10，balance 为正的待弥补余额。

## 规则与边界

使用 Decimal，金额按 ROUND_HALF_UP 到分。其他费用、境内委托分别取分后并入基数，
加计额、各项准扣额、税额各自取分。展示限额取分，其他费用超限判断使用未舍入值。

|项目|计算与边界|
|---|---|
|其他费用|前五项合计 × 10 / 90 为限，取实际与限额较小者。仅超过时 WARN OTHER_CAP|
|委托与加计|境内委托按 80% 计入。前五项＋合格其他＋合格委托之和乘 100% 或 120%，仅减加计额|
|招待费|取发生额 × 60% 与收入 × 0.5% 较小者|
|广告、福利|分别以收入 × 15%、工资 × 14% 为限，未超按实际扣除。三项调增为发生额减准扣额，正数触发对应 WARN|
|弥补前所得|利润＋调增合计−加计额。负数单列新增亏损，所得额最低为零|
|历史亏损|按年度先进先出，亏损年＋期限为最后可用年，此前余额结转，当年先抵再失效，之后全额失效。失效额大于零触发 WARN LOSS_EXPIRED|
|一般及高新|一般 25%，具备高新资格可选 15%，所有可用方案取最低税率，不叠加|
|小型微利|行业等条件通过、人数 ≤ 300、资产 ≤ 50000000 且弥补后所得 ≤ 3000000 时全额按 5%|
|所得断崖|其余小微条件均满足时，所得低于门槛无断崖提示，等于时 WARN AT_LIMIT，高于时 CRITICAL SMALL_CLIFF，全部所得回到 15% 或 25%|

内置演示所得 3000001.00 元，一般税额 750000.25 元，严格模式返回 2。模型不验证实际资质，
不计算广告费跨年结转、其他调整、预缴抵免或最终应补退税额。年度参数不随年份自动更新。

## JSON 输出

金额为两位小数字符串，年份、期限、人数、百分数为整数字符串，资格为布尔值。

- 顶层 policy、disclaimer 为参数标记和声明，year、book_profit 为年度和利润，before_losses 为弥补前所得。
- rd.items 含输入 rd 除 rate_pct 外七项。rd 另含 first_five、other_cap、other_eligible、
  entrusted_eligible、base、rate_pct、extra，分别为前五项、其他限额及计入额、委托计入额、基数、比例、加计额。
- adjustments 含 revenue、wages、total（调增合计）和 rows。rows 按 entertainment、advertising、welfare
  分组，每组含 actual、cap、allowed、addback（发生额、限额、准扣、调增）。
- losses 含 rows 数组（每行原四字段及 last_year、used、expired、closing），
  used、expired、closing 为历史弥补、失效、结转合计，new_loss 为本年新增亏损，taxable 为应纳税所得额。
- tax 含 headcount、assets、small_industry_ok、options、selected（所选键）、due（应纳税额）、cliff。
  options 的 standard、high_tech、small 各含 eligible、rate_pct、tax（不可用时为 null）。
  cliff 在其他小微条件不满足时为 null，否则含 limit、at_limit、plus_one、jump（门槛、门槛税额、多一元税额、差额）。
- alerts 为含 level、code、message 的数组。三项费用调增代码依次为 ENTERTAINMENT_ADDBACK、
  ADVERTISING_ADDBACK、WELFARE_ADDBACK。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库离线 CLI。
- `test_engine.py` 覆盖边界、输入校验、文档示例与 CLI。
