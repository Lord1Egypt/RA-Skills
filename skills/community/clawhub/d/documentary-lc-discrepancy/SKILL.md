---
name: documentary-lc-discrepancy
display_name: "信用证交单不符点筛查"
version: "1.0.0"
description: "Screen documentary credit dates, utilization and document conflicts offline."
description_zh: "按输入的营业日历和信用证参数复核交单日期、累计支用和单据差异。"
---
# 信用证交单不符点筛查

适用于单笔交单前预检、分批支用对账与不符点复核。仅供辅助筛查，不构成最终审计或银行决定，须由专业人员复核。全部规则、阈值和示例参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录运行，Python 3.10+，仅标准库。将下方 JSON 保存为 case.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

必选且互斥的来源为 --demo 或 --input 文件路径。--format 可选 json 或 md，默认 md。--strict-exit 使任一 CRITICAL 返回 2。其余成功均返回 0，输入或参数错误返回 1。-h 或 --help 显示帮助。

```json
{
  "calendar": {
    "start": "2026-06-01", "end": "2026-06-04",
    "open_days": ["2026-06-01", "2026-06-02", "2026-06-04"]
  },
  "shipment": "2026-06-01", "latest_shipment": "2026-06-02",
  "presentation": "2026-06-04", "presentation_days": 2, "expiry": "2026-06-04",
  "currency": "USD",
  "credit": {"amount": "50000", "quantity": 100},
  "tolerance_pct": {"amount": 2, "quantity": 0},
  "prior": [{"id": "U1", "amount": 20000, "quantity": 40}],
  "drawing": {"amount": 30000, "quantity": 60},
  "final": true,
  "expected_fields": {"goods": "组件甲"},
  "documents": [
    {"id": "发票", "currency": "USD", "amount": 30000, "quantity": 60,
     "fields": {"goods": "组件甲"}}
  ]
}
```

示例交单期满日为 2026-06-03，顺延至 2026-06-04，累计金额 50000，alerts 为空，pending_amount 为 "0"，严格模式返回 0。内置演示含休业日交单、金额超限和单据差异，严格模式返回 2。

## JSON 输入

示例列出全部字段，固定对象均必填且禁止额外键。UTF-8 可带 BOM，禁止重复键。文本非空，首尾禁止空格（Unicode 15.1 的 Zs）。任何位置均禁止 C0、DEL、C1、行与段分隔符和孤立代理码。日期统一 YYYY-MM-DD。

- calendar 的 start 和 end 为闭区间，open_days 为其中全部营业日的非空严格递增数组，其余日期视为休业。每个核对日期及其当日或下一营业日均须在区间内。
- shipment、latest_shipment、presentation、expiry 分别为实际装运、最迟装运、实际交单、原到期日。装运不得晚于交单，最迟装运不得晚于原到期日。presentation_days 为非负整数自然日，期满日不可溢出。
- currency 为三位大写英文字母。credit、drawing 分别给证载和本次的 amount 金额、quantity 数量。prior 为历史支用数组，可空，每项含唯一文本 id、amount、quantity。
- tolerance_pct 的 amount、quantity 分别为双向百分数，均限 0 至 100，2 表示 2%。final 为是否最终支用的布尔值。
- expected_fields 为非空文本键值映射，禁止使用 amount、quantity、currency 作为键。documents 为非空数组，每项含文本 id、currency、amount、quantity、fields。fields 为基准映射的文本字段子集，允许空对象，缺项触发差异。
- prior 与 documents 各自在数组内按解码后的原始文本精确判重，两个数组可使用相同 id。重复或非法 id 均返回 1，不出具报告。
- 两类 id 均禁用 Unicode 15.1 的全部格式字符（Cf，包括 U+200B 和 U+13430–U+1343F），范围固定，不随 Python 版本变化。另禁用 U+034F、U+115F–U+1160、U+17B4–U+17B5、U+180B–U+180F、U+2800、U+3164、U+FE00–U+FE0F、U+FFA0、U+E0100–U+E01EF。即使 id 只出现一次也检查。此附加限制仅适用于 id，不对业务文本做归一化或删改。
- 数值可用普通十进制 JSON 数字或数字字符串，整数部分 1 至 24 位，可带负号，小数部分最多 6 位，无指数。负零归零。除容差和天数外均须为正，金额须为 0.01 的整数倍，数量精确到 0.000001。

## 拟议规则与边界

|核对项|小于|等于|大于|
|---|---|---|---|
|实际装运对原最迟装运|通过|通过|LATE_SHIPMENT|
|模拟受理对顺延交单期满日|通过|通过|LATE_PRESENTATION|
|模拟受理对顺延到期日|通过|通过|EXPIRED|
|累计对上限|通过本项|通过|AMOUNT_OVER 或 QUANTITY_OVER|
|最终累计对下限|AMOUNT_UNDER 或 QUANTITY_UNDER|通过|通过本项|

- 装运当日加交单天数得原期满日。交单、期满、到期分别取当日或下一营业日。装运与最迟装运仅展示营业日对照，原日不变。实际装运或交单休业分别报 WARNING 的 SHIPMENT_CLOSED 或 PRESENTATION_CLOSED。
- 上下限按证载值乘以（1 ± 容差百分数 / 100），Decimal ROUND_HALF_UP 舍入至金额两位、数量六位。累计为历史合计加本次，非最终支用不查下限。
- 每张单据逐项比对本次金额、数量、币种和全部基准文本，数值按值、文本区分大小写精确比较。每个缺项或不一致报 DOC_MISMATCH。表中异常和单据差异均为 CRITICAL。

## JSON 输出

所有数值输出为去除小数尾零的十进制字符串。Markdown 展示同一核对结果。

- policy、disclaimer 为拟议标记与辅助声明，currency、final 沿用输入。pending_amount 有严重项时取本次全额，仅计一次，否则为 "0"。
- dates 含 shipment、latest_shipment、presentation、presentation_days、expiry 及原期满日 due。对应营业日为 shipment_open、latest_shipment_open、received、expiry_open、due_open。deadline 取后两者较早日。
- limits 下 amount 和 quantity 各含 credit、tolerance_pct、lower、upper、prior、drawing、total、balance，依次为证载、百分数、下限、上限、历史合计、本次、累计、上限减累计的有符号余额。
- alerts 为数组，每项含 level、code、message、expected、actual、doc_id、field。参考值和实际值为文本，缺项 actual 为 null，非单据项的后两字段为 null。
- Markdown 的 DOC_MISMATCH 分别标注单据 ID 和字段名，例如「单据 ID "A / B"，字段 "C"」与「单据 ID "A"，字段 "B / C"」。单据 ID、字段名、参考值和已提供的实际值均按 JSON 字符串加双引号，再做 Markdown 转义。缺项显示为「实际 未提供」，字面文本「缺失」显示为「实际 "缺失"」，字面文本「未提供」显示为「实际 "未提供"」。

## 局限与资源索引

仅处理同一银行日历、同币种同单位且应列示本次全额和全量的单据。历史支用由调用者事先汇总整理为有效记录。无汇率换算、时区截点、真伪鉴别或条款解释，待处理金额不代表损失。请只提供脱敏数据。

- engine.py 离线命令行引擎
- test_engine.py 标准库单元与进程内命令行测试
- SKILL.md 输入输出与规则说明
