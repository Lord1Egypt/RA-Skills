---
name: prc-stamp-duty-surtax-calc
display_name: "中国印花税（全税目合同/产权书据）与城建/教育费附加批核算及小微减半优惠审计器"
version: "1.0.0"
description: "Offline Decimal audit of taxable instruments, quarterly surtaxes and small-business relief."
description_zh: "批量复核印花税税目、增值税列示、漏报、附加税费和小微减免差异。"
---
# 使用示例

用于应税凭证和季度税费关账前复核。仅用于辅助预核算，不是正式纳税申报或最终审计结论。请复核属期、资格及政策。
所有税率、门槛、属期和优惠口径均为 **拟议 / PENDING_POLICY_PARAM**，使用前须按适用政策核实。

在技能目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input ledger.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

`--demo` 与 `--input` 必选其一，后者读 UTF-8 文件或用 `-` 读标准输入，均允许 UTF-8 BOM。
`--format json|md` 默认 json。输入错误返回 1，错误写入标准错误流。
成功默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARN 或无风险返回 0。演示含红线。

ledger.json 示例（应纳合计 85.00 元，差额 0.00 元，无预警）

```json
{
  "profile": "scenario",
  "qualification": "small_scale",
  "contracts": [
    {"id":"示例甲","category":"sales","amount":103000,"vat_mode":"itemized",
     "vat":3000,"booked_rate_pct":"0.03","booked":15,"filed":true}
  ],
  "quarters": [
    {"quarter":"2026Q1","zone":"city","sales":100000,"vat_paid":2000,
     "consumption_paid":0,"booked":{"urban":70,"education":0,"local":0}}
  ]
}
```

## 输入约定

示例展示全部字段，均必填，不允许多余或重复键。contracts 和 quarters 均为数组，不可同时为空。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义形式。
同批适用同一资格和情景。金额单位元，非负且不超过 10 的 30 次方，最多两位小数。
百分数 0 至 100，最多六位小数，0.03 表示 0.03%。数字或十进制字符串最长 40 字符，
仅允许可选负号、整数和可选小数部分。数字和数值字符串均拒绝科学计数法，拒绝布尔数值、非有限值和数值内的空白。负零按零。

|profile|季度销售额免征上限（含）|ip_transfer 税率|
|---|---:|---:|
|scenario 用户拟议测算|100000|0.05%|
|reference 参考口径|300000|0.03%|

scenario 的两项假设与财税〔2016〕12号及印花税法税目税率表的参考口径有差异。
本工具只处理季度附加。参考口径的 10 万元为月度门槛。
qualification 传已核验资格，none 系数 1，small_scale 小规模、small_low_profit 小型微利、
individual 个体工商户均为 0.5，符合多项只选一项。按财政部 税务总局公告2023年第12号
拟议适用 2023 至 2027 年，凭证属期由调用方核实。

### contracts 应税凭证

id 全批唯一，1 至 64 个英文字母、数字、下划线、短横线或基本汉字（U+4E00 至 U+9FFF）。
category 选下表代码，booked_rate_pct 为账载减免前税率，booked 为账载减免后税额，
filed 为是否已申报的 JSON 布尔值。仅传已到申报核查时点的应税凭证。

|category|税目|税率|
|---|---|---:|
|loan / finance_lease|借款 / 融资租赁|0.005%|
|sales / processing / construction|买卖 / 承揽 / 建设工程|0.03%|
|transport / technology|运输 / 技术|0.03%|
|lease / custody / warehousing / property_insurance|租赁 / 保管 / 仓储 / 财产保险|0.1%|
|land_grant / property_transfer / equity_transfer|土地使用权出让 / 土地使用权、房屋等转让 / 非证券交易股权转让|0.05%|
|ip_transfer|商标专用权、著作权、专利权、专有技术使用权转让|见情景|
|capital|营业账簿|0.025%|

amount 为本方适用税目的正金额（如借款本金、租金、运费或保险费）。
vat_mode 为 itemized 时，vat 为列明的增值税额，须小于 amount，税基为 amount 减 vat。
included 表示含税未单列，none 表示无须扣除，两者均须 vat 为零并全额计税。
capital 仅允许 none，填实收资本（股本）与资本公积合计的应税新增额，不含盈余公积。

### quarters 季度附加

quarter 形如 2026Q1，范围 2023Q1 至 2027Q4，严格递增，每季一个地区口径。
zone 为 city 市区 7%、town 县城或镇 5%、other 其他 1%。
sales 为全季销售额。vat_paid 与 consumption_paid 分别为已按适用规则调整的境内增值税、
消费税计征额，两者之和为附加税基。booked 内 urban 城建税、education 教育费附加（3%）、
local 地方教育附加（2%）均为减免后账载金额。

|边界|处理|
|---|---|
|sales 小于或等于上限|两项教育附加免征，城建税照算|
|sales 大于上限|三项均计征|
|账载低于、等于、高于应纳|依次为 CRITICAL UNDERBOOKED、无金额预警、WARN OVERBOOKED|
|filed 为假或账载率不等于税目税率|分别报 CRITICAL UNFILED、RATE_MISMATCH，即使金额相等|
|included|WARN VAT_UNITEMIZED，不推算进项或销项|
|列明正税额且税率匹配，账载高于应纳并等于按总额计税结果|另报 WARN VAT_OVERBOOKED|

各凭证、各季各税费独立计算，免征为零，否则税基 × 百分数 ÷ 100 × 系数，
最后一次 ROUND_HALF_UP 到分再求和。差额为账载减应纳，正负差异不抵销预警。

## JSON 输出

- title、policy、disclaimer 为标题、拟议标签、免责声明。profile、qualification 回显，
  quarter_limit、ip_rate_pct、factor 为季度上限、知识产权转让百分数、减征后计征系数。
- contracts 每行回显全部凭证字段，增加 base、rate_pct、due、delta。
- quarters 每行回显除 booked 外的季度字段，增加 education_exempt 布尔值和 fees 对象。
  fees 的 urban、education、local 均含 base、rate_pct、due、booked、delta。
- base 为税基，rate_pct 为减免前百分数，due 为应纳，delta 为差额。
  totals 含 due、booked、delta，合计所有凭证和附加。金额为两位小数字符串，百分数与系数为十进制字符串。
- alerts 为数组，每条含 id（凭证编号或季度/税费代码）、level、code、message（中文提示）。

## Markdown 输出

`--format md` 列出测算参数、印花税明细、各季附加税费、合计与预警。
印花税表的凭证编号和预警中的 id 均用行内代码显示，保留下划线等原字符，便于区分 `A` 和 `__A__`。

## 使用限制

不判断主体资格、合同实质或其他免税条件，不处理证券交易、混合税目拆分、留抵退税调整、
跨区分摊和申报期限推算。需先核实税基与减免资格。未录入台账的凭证无法发现。

## 资源索引

- `engine.py` 离线命令行与脱敏演示
- `test_engine.py` 边界、冲突、文档示例与命令行测试
