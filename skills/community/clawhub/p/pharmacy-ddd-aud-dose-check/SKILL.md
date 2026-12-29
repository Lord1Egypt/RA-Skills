---
name: pharmacy-ddd-aud-dose-check
display_name: "医院药房抗菌药物使用强度（AUD / DDDs）合规监测与超剂量/重复用药预审器"
version: "1.0.0"
description: "Audit ward and hospital DDDs, AUD, dose ranges, overlapping therapy and prophylaxis duration offline."
description_zh: "按住院床日汇总药物强度，预筛日剂量、重复用药和清洁切口预防时长。"
---
# 医院药房抗菌药物使用强度与处方预审

仅供药房分析辅助质控，不构成临床处方建议或最终审计结论。适用于住院用量月报、处方复核和清洁切口预防用药抽查。
所有默认值、自定义上限及剂量参考范围均为**拟议 / PENDING_POLICY_PARAM**，不认定法定标准。示例均为模拟数据。

## 使用示例

在技能目录下运行，Python 3.10+，无需安装依赖。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`--strict-exit` 使任一 CRITICAL 返回 2，演示包含此情形。仅 WARNING 或无提示返回 0，未开启严格模式的有效输入返回 0。无效输入或参数返回 1，错误写入 stderr。

以下为 input.json，预期全院 DDDs 和 AUD 均为 40，特殊级占比为 0%，处方折算上限为 500 mg/日，时长 24 小时，无预警。

```json
{
  "agents": [{"id":"A","who_ddd_grams":"2","special":false}],
  "wards": [{"id":"W1","kind":"general","bed_days":100,"usage":[{"id":"A","grams":80}]}],
  "policy": {"hospital":40,"general":40,"icu":60,"special_pct":10,"window_hours":24},
  "prescriptions": [
    {"id":"R1","patient":"P1","atc5":"J01AA01","start":"2026-01-01T08:00",
     "end":"2026-01-02T08:00","daily_mg":500,"unit":"mg/kg/day",
     "weight_kg":50,"min":5,"max":10,"clean_prophylaxis":true}
  ]
}
```

## JSON 输入

UTF-8 对象，允许 BOM。拒绝重复键、未知字段和空值。数值为非负十进制数或同格式字符串，整数部分 1–12 位，小数部分至多 6 位，负零归零，禁指数及布尔替代。标识符区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,31}`，仅传脱敏代号。

|根字段|结构与条件|
|---|---|
|agents|1–256 项数组。每项 id 唯一，who_ddd_grams 为正数，special 为特殊级布尔标记。按药物及给药途径提供已核验的 WHO DDD 克数|
|wards|非空数组。每项 id 唯一且禁用 HOSPITAL，kind 为 general 或 icu，bed_days 为正整数，usage 为数组。用量项 id 引用目录且病区内唯一，grams 为总克数。空数组表示零用量|
|policy 可选|对象，可逐项覆盖示例中的五个默认值。hospital、general、icu 为正 AUD 上限，special_pct 为 (0,100] 百分数，window_hours 为 24 或 48|
|prescriptions 可选|独立处方数组，默认空。每项字段如下|

- id 为唯一处方代号，patient 为患者代号。atc5 匹配 `[A-Z][0-9]{2}[A-Z]{2}[0-9]{2}`，前五字符推导 ATC-4。
- start 和 end 均为同一时间基准的 YYYY-MM-DDTHH:MM，结束不得早于开始。clean_prophylaxis 可选布尔值，默认 false。
- daily_mg 为正的日总毫克数。unit 为参考单位 mg/day 或 mg/kg/day。min、max 为该单位的日剂量范围，0 ≤ min ≤ max 且 max > 0。仅 mg/kg/day 必填并允许正数 weight_kg，此时两端乘体重后比较。

## 规则与边界

单药 DDDs = grams / who_ddd_grams。AUD = 总 DDDs × 100 / 总床日。全院汇总同期间不重复病区的用量和床日。特殊级占比 = 特殊级 DDDs × 100 / 总 DDDs，分母为零返回 null 且不预警。按未舍入值判断。

|条件|低于|等于|高于|
|---|---|---|---|
|AUD 对应上限|通过|通过|CRITICAL AUD_HIGH|
|特殊级占比上限|通过|通过|WARNING SPECIAL_HIGH|
|日剂量下限|WARNING DOSE_LOW|通过|再查上限|
|日剂量上限|再查下限|通过|CRITICAL DOSE_HIGH|
|清洁切口预防单张处方起止时差与时限|通过|通过|CRITICAL PROPHYLAXIS_LONG|

同患者两处方时间闭区间相交（含端点）且 ATC-5 相同报 CRITICAL DUP_ATC5，否则 ATC-4 相同报 CRITICAL DUP_ATC4。每对至多一条。不同患者、无重叠或仅前三字符相同均不触发。

## JSON 输出

- 根对象 title、policy、disclaimer 为标题、拟议标记、声明字符串。limits 为生效的五项 policy 参数对象。
- hospital 为全院对象，wards 为病区对象数组。两者字段均为 id、kind、bed_days、agents、ddds、aud、aud_limit、special_pct。全院 id 为 HOSPITAL、kind 为 hospital。agents 数组每项含 id、grams、who_ddd_grams、special、ddds，全院列全目录，病区列已填用量。
- prescriptions 数组每项含 id、atc5、daily_mg、min_daily_mg、max_daily_mg、duration_hours、clean_prophylaxis。上下限已折算为 mg/日。
- alerts 数组每项含 level、code、target、message，均为字符串。target 为范围或处方代号，配对时用 / 分隔。
- 数值输出为普通十进制字符串，商按 ROUND_HALF_UP 保留至多六位小数，去尾零。布尔标志保持布尔类型。

本工具不核验目录版本、编码真实性、适应证或患者个体情况，不推断多张处方的累计疗程，不从处方反推库存用量。结果交药师复核。

## 资源索引

- `engine.py` 离线 CLI、演示和报告。
- `test_engine.py` 单元测试与 CLI 验证。
