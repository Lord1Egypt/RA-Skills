---
name: hazwaste-manifest-balance
display_name: "工业危废/固废转移联单重量平衡核对、贮存超期红线与处置费合规审计器"
version: "1.0.0"
description: "Reconcile industrial waste ledgers, shipment weights, storage, permits and disposal invoices offline."
description_zh: "按类别核对收发存、联单磅差、在库期限、双方许可和处置费发票。"
---
# 工业危废与固废联单核对

适用于单仓单期盘点、转移复核和处置费结算。仅供 EHS 辅助预检，不是主管部门申报或最终审计结论。
所有阈值、延期与计费规则均为**拟议 / PENDING_POLICY_PARAM**，请按适用要求和合同复核。
不联网核验证照、延期批文或发票真伪，不判定违法事实。仅检查期末在库批次及期末容量，不推断期内峰值或已出库批次库龄。

## 使用示例

Python 3.10+，从仓库根目录运行。将下方 JSON 保存为工作数据文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

必须在 `--demo` 和 `--input 路径` 中二选一。仅当原始路径参数恰为 `-` 时读取标准输入。
读取名为 `-` 的文件请使用 `--input ./-`、Windows 下的 `--input .\-` 或该文件的绝对路径。
`--format json|md` 默认 md。有效输入通常返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。
参数、文件或输入错误返回 1，错误写入标准错误流。演示含严重告警。下例无告警，应付 1980 元。

```json
{
  "start": "2025-01-01", "as_of": "2025-12-31",
  "capacity_t": 5, "max_days": 365, "tolerance_pct": 1,
  "ledger": [
    {"code":"HW01","opening_t":0,"generated_t":15,"out_t":10,"closing_t":5}
  ],
  "batches": [
    {"id":"B1","code":"HW01","generated_on":"2025-01-01","weight_t":5}
  ],
  "permits": [
    {"id":"C","role":"carrier","codes":["HW01"],"valid_from":"2025-01-01","expires":"2025-12-31"},
    {"id":"D","role":"disposer","codes":["HW01"],"valid_from":"2025-01-01","expires":"2025-12-31"}
  ],
  "manifests": [
    {"id":"M1","code":"HW01","transferred_on":"2025-12-31","shipped_t":10,"received_t":"9.9",
     "carrier":"C","disposer":"D","rate":200,"invoice_id":"I1","invoice_amount":1980}
  ]
}
```

## JSON 输入

除下述可选项外，示例字段均必填，不接受其他字段。使用 UTF-8（可带 BOM），禁止重复键。
字段名和字符串值不得含 C0、DEL 或 C1 控制字符（U+0000–001F、U+007F–009F），转义后也不例外。
日期为 YYYY-MM-DD，区间含两端。编号与类别仅用脱敏标识，须匹配 `[A-Z][A-Z0-9_-]{0,31}`，不可使用 NAN、INFINITY。
每个数组最多 10000 项，同表 id 唯一。

业务数值须为有限非负数且小于 10 的 12 次方，布尔值无效。两种输入形式的规则如下。

- JSON 数字可用科学计数法，按应用指数后的 Decimal 小数位数校验。例如 `1e-6` 可用作重量，`0e-7` 超限。
- 普通十进制字符串仅允许可选负号、1 至 12 位 ASCII 整数和可选小数部分。前导零计入整数位数，符号不计。容量 `"000000000005"` 有效，`"0000000000005"` 无效。小数点后至少一位数字，不接受空白、正号或科学计数法。

重量（吨）和容差百分数最多 6 位小数，单价和票额最多 2 位，max_days 不允许小数位。
两种形式均计入末尾零，零和负零也须先通过精度校验。超限返回 1，不做舍入。允许为零的字段在校验通过后将正负零统一输出为 `"0"`。

- start 至 as_of 为核对期间。capacity_t 为正容量。可选 max_days 为正整数天，默认 365，tolerance_pct 默认 1，范围 [0,100)，最多 6 位小数。
- ledger 非空，每个 code 一行。opening_t、generated_t、out_t、closing_t 依次为期初、产生、转出、期末。
- batches 为全部期末在库批次。id、code、generated_on（不晚于截止日）、weight_t（正数），可选 extension_until 为已获批延期截止日，须晚于原期限。
- permits 每条为一个角色的许可。id、role（carrier 运输或 disposer 处置）、codes（不重复类别数组，可空）、valid_from 至 expires。
- manifests 每条含 id、code、期间内的 transferred_on、正数 shipped_t、received_t（可为零）、carrier 和 disposer（对应许可 id）、rate（元/吨）、唯一 invoice_id 和 invoice_amount（元）。按一单一票核对，不拆分税费。
- 批次和联单 code 必须在台账中。无对应记录时 batches、permits、manifests 可用空数组。台账间矛盾保留为告警。

## 判定边界与输出

|检查|通过条件|不满足时的 CRITICAL 代码|
|---|---|---|
|分类平衡|期初 + 产生 − 转出 = 期末|BALANCE|
|按类核对|联单发出合计 = 转出，批次合计 = 期末|OUT_TOTAL、STOCK_TOTAL|
|联单磅差|绝对收发差 × 100 ≤ 发出 × 容差百分数|WEIGHT_GAP|
|在库天数|截止日减产生日 ≤ 上限，或延期覆盖截止日|OVERDUE|
|容量|台账期末和批次总量各自 ≤ 容量|CAPACITY|
|双方许可|角色匹配、类别精确命中、转移日在有效期内|NO_PERMIT、SCOPE、VALIDITY|
|处置费|票额 = 实收 × 单价按 ROUND_HALF_UP 舍入至分|FEE|

超过原期限但延期仍有效时仅就该项报 WARNING / EXTENDED。许可缺失或角色不符时跳过该角色的范围及日期判断。

JSON 输出所有业务数值均为普通十进制字符串。Markdown 按风险、台账、批次、联单与处置费展示。
Markdown 中的告警引用、表格编号和类别均用行内代码显示，保留下划线等字符。JSON 中的标识保持原值。

- 顶层 title、disclaimer、policy 为标题、声明和参数标记，start、as_of、capacity_t、max_days、tolerance_pct 为生效参数，closing_t、batch_t 为全仓期末账面和批次总重。
- ledger 保留输入行并增加 expected_t（应存）、delta_t（期末减应存）、manifest_t（联单发出合计）、batch_t（在库合计）。
- batches 保留输入行并增加 age_days（产生当日为 0）。
- manifests 保留输入行并增加 gap_t（绝对差）、gap_pct（绝对差除以发出乘 100，展示最多 18 位小数，判定不舍入）、due（应付）、fee_delta（票额减应付）。
- alerts 数组每项含 level、code、ref（类别、批次或联单编号，仓库用 WAREHOUSE）、message。无告警为空数组。

## 资源索引

- `engine.py` 离线命令行引擎与内置演示
- `test_engine.py` 边界、输入和命令行回归测试
