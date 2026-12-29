---
name: freight-volumetric-ltl-audit
display_name: "物流零担/整车（LTL/FTL）泡重（体积重）与实重计费核对、附加费及多点运费审计器"
version: "1.0.0"
description: "Check dimensional weight, weight breaks, fuel, accessorials and truckload crossover."
description_zh: "按同线路费卡核对运费、识别重复运单与未批附加费，测算拼载和包车临界载重。"
---
# 运费核对

适用于境内或跨境同线路、同币种、同费卡的一批账单。所有费卡、审批范围、步长、指数及容差均为拟议 / PENDING_POLICY_PARAM。本工具仅辅助核对，结果不构成最终审计结论。

## 使用示例

在本目录运行 Python 3.10+。--demo 和 --input 必须二选一，--format 支持 json（默认）或 md。有效输入默认返回 0，加 --strict-exit 后遇 CRITICAL 返回 2，仅 WARNING 或无风险返回 0。参数、文件或输入错误返回 1，错误写入 stderr。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input batch.json --format json --strict-exit
```

将以下 UTF-8 JSON 保存为 batch.json。此例泡重 96 kg，进档至 100 kg，节省 88.00，基础费 200.00、燃油 20.00、多点费 24.00，应付 244.00。仅有 WEIGHT_BREAK，严格模式返回 0。整车临界载重 330 kg。

```json
{
  "dim_divisor": 5000,
  "step_kg": "0.5",
  "breaks": [{"from_kg": 0, "per_kg": 3}, {"from_kg": 100, "per_kg": 2}],
  "fuel_index": 105,
  "fuel_bands": [{"from_index": 0, "pct": 5}, {"from_index": 100, "pct": 10}],
  "approved_fees": {"multi_stop": 12},
  "ftl_base": 660,
  "invoices": [
    {"tracking_id": "BOX-A", "mode": "LTL", "length_cm": 100, "width_cm": 80,
     "height_cm": 60, "gross_kg": 72, "stops": 3, "fees": ["multi_stop"], "billed": 244}
  ]
}
```

## 输入契约

示例中的顶层字段、档位字段和运单字段全部必填，禁止额外字段和重复键。approved_fees 中的各项费用均可省略。字段名和字符串值禁止包含 C0、DEL 和 C1 控制字符，即使使用 JSON 转义也会拒绝。

数值可用 JSON 数字或十进制字符串，范围 0 至 1000000000，整数部分为 1 至 10 位 ASCII 数字。字符串可含前导零，未加引号的数字须符合 JSON 语法。禁止科学计数法、数值字符串内的空白、布尔及非有限值。小数点后须有数字。

两种写法均按输入的小数位数校验，尾零计入位数。billed、ftl_base 和 approved_fees 各单价最多 2 位小数，stops 不允许小数点，其余数值（含 per_kg）最多 6 位小数。零也受相同限制，校验通过后负零归零。例如 billed 和已批单价可填 `-0.00` 或 `"-0.00"`，填 `0.000`、`"0.000"` 或 `0.010` 均返回 1，不生成报告。

|字段|含义与限制|
|---|---|
|dim_divisor、step_kg|正数，分别为 cm³/kg 体积除数、kg 向上进位步长|
|breaks|1 至 100 档。from_kg 从零严格递增且为步长整数倍，per_kg 为正且不递增，全重单价|
|fuel_index、fuel_bands|当前指数和 1 至 100 档费率。from_index 从零严格递增，pct 为百分数，10 表示 10%|
|ftl_base|正数，单车基础包价|
|approved_fees|已批费用代码到单价的对象，可为空。liftgate 尾板、residential 住宅、remote_area 偏远、oversize 超限按单计，multi_stop 按首点以外每点计|
|invoices|1 至 1000 条，每行代表一个外包装或等效长方体|
|tracking_id、mode|脱敏运单号为 1 至 64 位 ASCII 字母、数字、下划线或短横线，首位字母或数字，区分大小写。模式为 LTL、FTL 或 EXPRESS|
|length_cm、width_cm、height_cm、gross_kg|正数，外尺寸厘米及毛重公斤|
|stops、fees、billed|卸货点正整数、实际列收的上述代码数组（可空，不重复）、含附加费账单总额。列收 multi_stop 至少两点|

## 规则和边界

|条件|处理|
|---|---|
|实重小于、等于、大于长×宽×高÷除数|取较大值，恰好整步不增，超过即进位，按原始体积和除数判断|
|重量或指数达到档底|含下界，不含下一档下界。零担和快递比较本档全重与所有更高档起重价，等价取较轻者，省钱报 WARNING WEIGHT_BREAK|
|整车|重量仅展示，直接用包价。各模式基础费先按 ROUND_HALF_UP 到分，再乘命中百分率并同法到分，另加已批且列收的费用|
|运单号完全重复、列收未批代码|分别报 CRITICAL DUPLICATE_TRACKING、UNAPPROVED_FEE，未批费用不计入应付|
|账单减应付|负值报 WARNING UNDERCHARGE，0 至 0.01 含端点无差额告警，大于 0.01 报 CRITICAL OVERCHARGE|

拼载只取每个运单首次出现且为 LTL 的行。逐单取实重与泡重较大值后求和，仅进位一次，再优化档价。两方案同加这些行已批列收费用和各自燃油费。按步长二分查找整车总价首次小于或等于拼载总价的载重。假设一车可装下，未校验限重、容积、路线可行性、费项发生凭证或时效。指数由用户提供，无联网、汇兑、税费或港口滞箱测算。

## JSON 输出

数值均为普通十进制字符串，金额两位，dim_kg 展示六位。Markdown 为中文摘要。

- 顶层 policy、disclaimer、dim_divisor、step_kg、fuel_pct、tolerance 分别给出参数状态、声明、除数、步长、命中百分数和容差。
- invoices 数组逐行含 tracking_id、mode、volume_cm3、gross_kg、dim_kg、chargeable_kg（进位重）、priced_kg 和 per_kg（计价重及单价，整车两者为 null）、break_saving（基础费节省）、base、fuel、fee_amounts（核准代码到金额）、expected、billed、delta。
- comparison 无可拼载行时为 null，否则含 load_kg、shared_fees、ltl_total、ftl_total、breakeven_kg、cheaper（LTL、FTL 或 TIE）。
- alerts 为告警数组，每项含 tracking_id、level、code、detail，无告警为空数组。

## 资源索引

- engine.py 提供离线命令行与内置演示。
- test_engine.py 提供标准库单元测试和命令行验证。
