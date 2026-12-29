---
name: revolver-unused-fee
display_name: "循环授信未用额度费复核"
version: "1.0.0"
description: "Check dated revolving commitments, drawings and eligible LC reserves. Accrue unused fees by calendar quarter and flag overdraws or missing rates."
description_zh: "按生效日与自然季复核未用额度费，提示超额占用和费率缺失。"
---
# 循环授信未用额度费复核

适用于单笔循环授信按实际日历天数计费的对账。仅为辅助工具，须人工复核，不构成最终审计结论。
计费参数、阈值和舍入口径均为**拟议 / PENDING_POLICY_PARAM**，使用前须对照协议确认。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一。可选 `--format json|md`，默认 md。
输入错误写入标准错误并返回 1。正常生成报告返回 0，加 `--strict-exit` 且有 CRITICAL 时返回 2。
演示含超额及缺费率，前两条命令分别返回 2、0。

下例为 UTF-8 的 input.json，首季 2 天每天 8 元，次季 2 天每天 6 元，完整合计 28.00 元，返回 0。

```json
{
  "start": "2026-03-30",
  "end": "2026-04-03",
  "changes": [
    {"id":"A","date":"2026-03-30","limit":1000000,"drawn":100000,
     "lc_reserve":100000,"lc_eligible":true,"annual_rate_pct":"0.36","day_basis":360},
    {"id":"B","date":"2026-04-01","drawn":300000}
  ]
}
```

## JSON 输入

根对象仅含必填 start、end、changes。日期均为 YYYY-MM-DD，起日早于止日，含首不含尾。
changes 为非空数组，按生效日严格递增，首行必须从 start 开始，所有日期均在期内。
同日变更合并成一行。拒绝重复键、未知字段和空变更。

|变更字段|类型及约束|
|---|---|
|id|每行必填，唯一字符串，1 至 64 位 ASCII 字母、数字、下划线或短横线|
|date|每行必填，生效日期字符串|
|limit、drawn、lc_reserve|首行必填，分别为承诺额度、提款余额、信用证预留余额，单位元，最多两位小数|
|lc_eligible|首行必填，布尔值，表示该笔预留整体是否可抵扣|
|day_basis|首行必填，年计息天数，限 360、365、366|
|annual_rate_pct|可选，年费率百分数，0 至 100，最多八位小数，0.36 表示 0.36%，null 表示缺失|

后续每行至少更新一个业务字段，填变更后的绝对值，省略字段沿用前值。首行省略费率视为缺失。
数值接受普通十进制 JSON 数字或数字字符串，非负，金额整数部分最多 24 位。
拒绝布尔数值、科学计数法、非有限数、空白及控制字符。负零按零处理。

## 规则与边界

按变更日及自然季首日切段。占用等于提款余额加合格信用证预留，不合格预留抵扣为零。
日费等于未用额度 × 年费率百分数 ÷ 100 ÷ 日基数，段费等于未舍入日费 × 实际天数。

|条件|结果|
|---|---|
|占用小于额度|差额计费|
|占用等于额度|未用为零，无超额告警|
|占用大于额度|未用为零，超出部分触发 CRITICAL OVERDRAW|
|费率为零|日费和段费为零|
|费率缺失|即使未用为零也逐段触发 CRITICAL MISSING_RATE，可与超额同时出现|

日费、段费分别展示到分。季度先汇总未舍入费用再按 ROUND_HALF_UP 到分，全期加总各季展示金额。
缺费率时该段日费、段费和相关季度及全期完整费用均为 null，已知小计只含有费率的区间。
不自动调整闰年日基数，不推断抵扣资格，不处理多币种、阶梯费率或超额罚费。

## JSON 输出

- 根对象含 title（标题）、policy（拟议标记）、disclaimer（人工复核声明）、intervals、quarters、alerts 三个数组，以及 known_fee（已知合计）、total_fee（完整合计）。
- intervals 每项含 id（最近变更）、start、end、quarter（YYYY-Q1 至 YYYY-Q4）、days（整数天数）、limit、drawn、lc_reserve、lc_eligible（布尔）、deducted_lc（实际抵扣）、unused（未用）、overdraw（超额）、annual_rate_pct（百分数字符串或 null）、day_basis（整数）、daily_fee、fee（段费）。
- quarters 每项含 quarter、known_fee（已知小计）、fee（完整季费）。
- alerts 每项含 id、start、end、level（CRITICAL）、code（OVERDRAW 或 MISSING_RATE）、message（中文说明）。无告警时为空数组。
- 金额均为两位小数字符串，待核费用为 null。日期、标识与说明均为字符串。

## 资源索引

- `engine.py` 提供命令行、脱敏演示、校验、计费及报告。
- `test_engine.py` 覆盖计费边界、输入校验、示例与退出码。
