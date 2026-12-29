---
name: fixed-asset-inventory-recon
display_name: "政企固定资产盘点账实核对（盘盈/盘亏/报废年限/直线折旧复算与卡片异常体检器）"
version: "1.0.0"
description: "Reconcile fixed asset cards with physical scans and verify straight-line depreciation offline."
description_zh: "按资产编码核对盘盈盘亏、位置和保管岗，复算折旧，提示超期在用及序列号异常。"
---
# 政企固定资产盘点账实核对（盘盈/盘亏/报废年限/直线折旧复算与卡片异常体检器）

本工具仅辅助核对，不构成最终审计结论或报废审批依据。所有规则、容差、折旧年限和残值率均为**拟议 / PENDING_POLICY_PARAM**，请按适用制度复核。仅处理脱敏快照，每个编码对应一件资产。

## 命令

在仓库根目录运行。将下方示例保存为当前目录的 input.json 即可使用第二条命令。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。成功返回 0，加 `--strict-exit` 时有 CRITICAL 返回 2，只有 WARNING 仍返回 0。输入或参数错误写 stderr 并返回 1。`-h` 或 `--help` 显示帮助。演示含盘亏，第一条返回 2。

## 输入

```json
{
  "as_of": "2025-12",
  "tolerance": "0.01",
  "ledger": [
    {
      "asset_code": "A", "location": "库甲", "custodian": "岗甲", "serial_number": "S1",
      "original_cost": 1200, "salvage_rate": "0.05", "useful_months": 12,
      "start_month": "2025-06", "book_accumulated": "570.00",
      "active": true, "approval": "NONE"
    }
  ],
  "physical": [
    {"asset_code": "A", "location": "库甲", "custodian": "岗甲", "serial_number": "S1"}
  ]
}
```

示例返回 0，A 为 MATCHED、OK，已过 6 个月，标准月提 95.00 元，累计 570.00 元，净值 630.00 元。

UTF-8 JSON 对象，可带 BOM。拒绝重复键、额外字段和缺失必填项。除下述可选项外均必填。

|范围|字段与约束|
|---|---|
|根|as_of 盘点月。ledger 台账和 physical 实盘为对象数组，可单侧为空。tolerance 可选，非负金额，默认 0.00 元。|
|两表|asset_code 同表唯一，location 位置，custodian 保管岗，serial_number 序列号仅实盘可省。均为 1 至 64 字符的标识串，仅允许英文字母、数字、汉字（一至龥）、下划线、点和短横线。逐字区分大小写。|
|台账金额|original_cost 原值大于零，book_accumulated 账提累计在零至原值之间，含端点。|
|台账期限|start_month 起始月不得晚于 as_of，两者均为 YYYY-MM，年份 0001 至 9999。useful_months 为正整月数，salvage_rate 为 0 至 1 的残值比例，最多八位小数。|
|台账状态|active 为 JSON 布尔值，approval 为 NONE（未批准）、SCRAP（报废已批）或 EXTENSION（延期已批）。|

数值接收非负定点 JSON 数字或数字字符串，整数部分最多 16 位，金额单位元，最多两位小数。拒绝指数、布尔值及非有限数。零值允许最多八位小数，负零归零。

## 拟议核对规则与边界

|条件|结果|
|---|---|
|仅实盘 / 仅台账|SURPLUS 盘盈预警 / SHORTAGE 盘亏 CRITICAL|
|双侧编码相同|位置、保管岗、已提供的序列号一致为 MATCHED，否则 MISMATCH，分别追加 LOCATION_DRIFT、CUSTODIAN_MISMATCH、SERIAL_MISMATCH，可并存|
|两表同一序列号关联不同编码|所有相关编码追加 DUPLICATE_SERIAL，同一编码两侧出现一次不触发|
|已过月数小于或等于寿命 / 超过寿命|前者不提示，后者仅在 active 为 true 且 approval 为 NONE 时追加 OVER_LIFE|
|账提减应提的绝对值小于、等于 / 大于 tolerance|前两种不提示，超过才追加 DEPRECIATION_DRIFT|

已过月数取盘点月与起始月之差，同月为零，次月计一月。可折旧额为原值乘以（1 减残值率）。标准月提为可折旧额除以寿命月数。累计应提按可折旧额乘以已过月数与寿命的较小值再除以寿命，最高为原值减已舍入残值。残值为原值乘以残值率。使用 Decimal 和 ROUND_HALF_UP，分别舍入到分，累计计算不使用舍入后的月提。净值为原值减累计应提。

所有台账卡片均复算，包括盘亏卡片。状态和审批仅影响超期提示。未模拟停提、减值、改造或延期后的新计提安排，不核验审批真实性。盘盈缺少原值时不估值。

## 输出

JSON 根对象含 title 标题、policy 拟议标识、disclaimer 辅助工具声明、as_of 盘点月、tolerance 容差、duplicate_serials（重复序列号映射到排序去重编码数组）、assets（按编码升序的对象数组）。金额是两位小数字符串，月数是整数字符串。

- 每项含 asset_code、status（MATCHED、MISMATCH、SURPLUS、SHORTAGE）、level（盘亏 CRITICAL 优先，其余有标记 WARNING，无标记 OK）、flags（上述异常代码数组，含盘盈或盘亏代码）。MATCHED 可同时有卡片预警。
- ledger、physical 各为含 location、custodian、serial_number 的对象，缺侧为 null，省略的实盘序列号为 null。
- depreciation 盘盈为 null，否则含 elapsed_months 已过月数、useful_months 寿命、original_cost 原值、residual 残值、monthly 标准月提、accumulated 累计应提、net_value 净值、book_accumulated 账提累计、delta 账提减应提。
- md 输出中文账实核对和折旧复算表，有重复序列号时附涉及编码。
