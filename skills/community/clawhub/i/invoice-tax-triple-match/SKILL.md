---
name: 44_invoice_tax_triple_match
display_name: 采购发票-合同-验收单三单匹配核验、增值税价税分离复算与重复报销风控器
version: "1.0.0"
description: Offline three-way AP matching, VAT checks, duplicate invoice and split billing screening.
description_zh: 对单份采购合同、累计验收单和一批发票进行数量、价格、日期、税额与报销风险核验。
examples_zh:
  - 付款前复算发票价税，检查累计开票是否超过验收量或合同上限。
  - 对照已报销票号和税号黑名单，筛查重复报销及疑似拆票。
---

# 采购发票-合同-验收单三单匹配核验、增值税价税分离复算与重复报销风控器

仅供辅助核验，不构成最终审计结论或付款授权。适用于同币种（人民币）、同计量单位、单一合同单价的正向采购。由调用方确认单据归属并提供脱敏标识。离线运行，不核验发票真伪、法定税率或名单来源。无折扣分摊、红冲、跨合同匹配或自动历史存储。按录入值独立核对单价和未税额，不推断单价含税口径，也不以数量乘单价替代未税额。

## 调用

Python 3.10+，在仓库根目录运行。将下方示例另存为当前目录的 input.json 即可使用文件模式。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。-h 或 --help 显示帮助。有效输入默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无风险返回 0。参数或输入错误返回 1，错误写入 stderr。上述三条命令依次返回 2、0、0。

## 输入示例

```json
{
  "contract": {
    "contract_id": "C-A", "contract_date": "2026-02-01", "vendor_tax_id": "V-A",
    "qty": 10, "unit_price": "100.00", "ceiling": "1100.00",
    "prior_amount": "110.00", "prior_qty": 1
  },
  "acceptance": {"acceptance_id": "A-A", "accepted_qty": 3},
  "invoices": [
    {
      "id": "R-A", "invoice_code": "DEMO", "invoice_no": "002",
      "invoice_date": "2026-02-02", "vendor_tax_id": "V-A", "qty": 2,
      "unit_price": "100.00", "pre_tax": "200.00", "tax_rate": "0.10",
      "tax_amount": "20.00", "total_amount": "220.00"
    }
  ],
  "blacklist": ["V-X"],
  "history": [{"invoice_code": "DEMO", "invoice_no": "001"}],
  "tolerance": "0.01", "approval_threshold": "10000.00", "near_ratio": "0.95"
}
```

## 字段约定

UTF-8 JSON 对象，可带 BOM。拒绝重复键、额外字段、空值和布尔值。标识为 1 至 64 位 ASCII 字母、数字、下划线或短横线，以字母或数字开头，统一大写并保留前导零。日期为有效 YYYY-MM-DD。数值可用 JSON 数或十进制字符串，整数部分最多 16 位，禁止指数、非有限值和空白。负零归零。金额最多两位小数，单价、数量及比例最多六位。每个数组最多 10000 项。

|位置|字段及约束|
|---|---|
|根对象必填|contract、acceptance 为对象，invoices 为非空对象数组|
|contract 必填|contract_id、vendor_tax_id 为标识，contract_date 为签约日期，qty、unit_price、ceiling 为正的合同量、单价、含税上限|
|contract 可选|prior_amount、prior_qty 为批前累计含税额和开票量，各自非负，默认 0|
|acceptance 必填|acceptance_id 为标识，accepted_qty 为非负累计验收量，含历史部分|
|invoices 每项均必填|id 为批内唯一记录标识，invoice_code、invoice_no、vendor_tax_id 为发票代码、号码、销方税号标识，invoice_date 为开票日期。qty、unit_price、pre_tax、total_amount 为正的数量、单价、未税额、含税额。tax_rate 为 [0,1] 小数比例，tax_amount 为非负税额|
|根对象可选名单|blacklist 为不重复的税号标识数组，history 为历史报销对象数组，每项仅含必填 invoice_code 和 invoice_no，组合唯一。两者默认空数组，历史仅供查重，不自动生成批前累计值|
|根对象可选参数（拟议 / PENDING_POLICY_PARAM）|tolerance 非负，默认 0.01 元。approval_threshold 为正，默认 10000 元。near_ratio 在 (0,1) 内，默认 0.95|

## 判定边界

按申报数组顺序累计批前值和本批所有记录，含冲突票及重复票。开票日可以乱序，逐票与签约日比较。所有可配阈值及默认值均为拟议 / PENDING_POLICY_PARAM。下表除拆票外均为 CRITICAL。

|风险码|触发条件|
|---|---|
|TOTAL_MISMATCH|未税额加税额与含税额不完全相等|
|VAT_MISMATCH|未税额乘税率与税额之差的绝对值严格大于容差，等于时通过。比较前不舍入，展示复算税额用 ROUND_HALF_UP 到分|
|OVER_CONTRACT_QTY|验收量大于合同量|
|OVER_ACCEPTED_QTY、CUMULATIVE_QTY|单票量、累计开票量分别大于验收量，等于通过|
|PRICE_MISMATCH、OVER_CEILING|单价与合同不等、累计含税额严格超过上限|
|EARLY_INVOICE|开票早于签约，同日通过|
|VENDOR_MISMATCH|销方税号与合同税号不等|
|BLOCKED_CONTRACT_VENDOR、BLOCKED_VENDOR|合同、发票税号分别精确命中黑名单|
|DUPLICATE_INVOICE|代码与号码组合命中历史或本批前序记录，标记后出现者|
|POSSIBLE_SPLIT（WARNING）|仅取未命中历史的首次出现票，同一销方同一开票日至少两张含税额分别在 [审批线 × near_ratio, 审批线) 内，且这些票合计达到审批线。仅提示人工复核，不认定舞弊|

## 输出

JSON 根对象包含以下字段。除两个数组外均为字符串，数值用普通十进制字符串，金额固定两位，原始税差保留计算精度。Markdown 展示同一批次的参数、风险和逐票复算表。

- title、disclaimer、policy 分别为标题、辅助核验声明、拟议参数标签。
- tolerance、approval_threshold、near_ratio 为生效参数。contract_id、acceptance_id、contracted_qty、accepted_qty、ceiling 为合同及验收摘要。
- rows 按输入顺序，每项含 id、invoice_code、invoice_no、invoice_date、qty、unit_price、pre_tax、tax_rate、tax_amount、total_amount，以及 expected_tax（复算税额）、tax_gap（绝对税差）、cumulative_qty、cumulative_amount（截至本票的累计量、额）。
- alerts 每项含 level（CRITICAL 或 WARNING）、code（上表风险码）、message（中文说明）、ids（关联记录标识字符串数组，合同范围为空数组）。无风险时 alerts 为空数组。

示例仅一行，expected_tax 为 "20.00"，cumulative_qty 为 "3"，cumulative_amount 为 "330.00"，无风险。
