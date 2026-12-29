---
name: autocall-memory-coupon
display_name: "自动赎回票据记忆票息核算"
version: "1.0.0"
description: "Calculate worst-of memory coupons, first autocall and maturity proceeds from supplied fixings."
description_zh: "根据逐期定盘价复核最差标的、记忆票息补付、首次自动赎回和到期本金。"
---
# 自动赎回票据记忆票息核算

仅供辅助核算，不构成最终审计结论或投资建议。全部障碍和期票息率统一标注为拟议 / PENDING_POLICY_PARAM。
适用于已有观察日序列的现金流复核。无行情获取、年化换算、折现、税费或交易日调整。

## 使用示例

在仓库根目录使用 Python 3.10+。下列 JSON 可保存为 input.json。

```json
{
  "principal": "1000",
  "initial_spots": {"A": 100, "B": 50},
  "call_barrier": "1.05",
  "coupon_barrier": "0.8",
  "loss_barrier": "0.6",
  "fixings": [
    {"date": "2026-03-31", "spots": {"A": 90, "B": 35}, "coupon_rate": "0.01"},
    {"date": "2026-06-30", "spots": {"A": 105, "B": 55}, "coupon_rate": "0.02"}
  ]
}
```

```sh
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例首期 R 为 0.7，未付 10。次期 R 为 1.05，补齐后合付 30.00，自动赎回本金 1000.00，全期共付 1030.00。
内置演示另含到期损失和未付票息，全期共付 53500.00。上述两条演示命令分别返回 2 和 0。

- 必选且互斥的来源为 `--demo` 和 `--input <path.json>`（UTF-8，可带 BOM）。
- `--format json|md` 默认 md。用 `-h` 或 `--help` 查看帮助。
- 有效输入默认返回 0。加 `--strict-exit` 后 CRITICAL 返回 2，正常或仅 WARNING 返回 0。输入或参数无效返回 1，错误写入标准错误流。

## JSON 输入

所有字段必填，禁止多余字段和重复键。键名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后解码所得字符同样受限。
数值可用普通十进制 JSON 数字或字符串，非负，整数部分 1 至 30 位，可带 1 至 18 位小数，仅用 ASCII 数字。
数值禁止布尔值、科学计数法（数字或字符串中的 e、E 指数形式）、非有限值、加号和空白。负零归零。比率用小数表示，0.01 表示 1%。

|字段|约束|
|---|---|
|principal|正本金，须为分的整数倍|
|initial_spots|非空对象，标的 ID 映射到正期初价。ID 区分大小写，限 1 至 64 位英文字母、数字、下划线、短横线|
|call_barrier、coupon_barrier|正赎回障碍、正票息障碍，独立判断|
|loss_barrier|损失障碍，(0, 1]|
|fixings|非空数组，每项仅含下列三个字段|
|date|真实日历日期字符串 YYYY-MM-DD，严格递增，末日为到期日|
|spots|非负定盘价对象，键与 initial_spots 完全一致|
|coupon_rate|当期非负票息率，直接乘本金|

先验证全部行，包括赎回日之后的行。未提供独立日历，无法识别整期遗漏。

## 规则与边界

R 取当日各标的定盘价除以期初价的最小值。用交叉相乘比较原始比率，展示值不参与判定。
仅在最小比率完全相等的标的中取 ID 字典序最小者（区分大小写，按 ASCII 顺序），与两个价格对象的键序无关。
例如 A、C、B 的期初价均为 100，定盘价分别为 100、80、80，则 B 和 C 并列最差，取 B，R 为 0.8。

|顺序|小于对应障碍|等于或高于对应障碍|
|---|---|---|
|每期先累计本金 × 当期票息率，再检查票息障碍|保留累计|一次支付累计并清零|
|随后检查赎回障碍（含末日）|继续或进入到期判断|首次命中即按面值赎回并停止|
|未赎回时仅末日检查损失障碍|支付本金 × R|支付面值|

Decimal 精度 160，ROUND_HALF_UP。未付票息保留原精度，终止时未达标部分不再支付。实际支付按笔舍入至分后汇总。

## JSON 输出

JSON 的 `worst_id` 直接返回原始 ID。Markdown 的观察明细表用行内代码显示最差标的，保留 `__A__` 等 ID 的原始字符。

- title、policy、disclaimer 为标题、拟议标记与免责声明。principal 为本金。barriers 对象包含 call_barrier、coupon_barrier、loss_barrier。
- observations 为截至终止日的逐期数组。每项含 date、worst_id（最差标的）、ratio（R 展示至多 18 位小数）、coupon_rate、coupon_hit（票息达标）、coupon_paid（当期实付）、unpaid（期末未付累计）、called（触发赎回）。coupon_hit 和 called 为布尔值。
- event 取 AUTOCALL、MATURITY_PAR 或 MATURITY_LOSS，分别表示自动赎回、到期面值偿还或到期跌破损失障碍。settlement_date 为终止日期。
- principal_paid 为实付本金，coupons_paid 为累计实付票息，total_paid 为两者合计。数值均为十进制字符串，本金及实付金额固定两位小数。
- alerts 为数组，每项含 level、code、message。到期跌破损失障碍报 CRITICAL / LOSS_BARRIER_BREACH，终止时仍有未付票息报 WARNING / UNPAID_COUPON，无预警为空数组。

## 资源索引

- `engine.py` 提供命令行核算、脱敏演示和中文报告。
- `test_engine.py` 覆盖边界、输入校验、示例与命令行退出码。
