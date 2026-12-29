---
name: futures-delivery-basis
display_name: "国债期货最廉交割券筛选"
version: "1.0.0"
description: "Rank deliverable bond candidates by exact net basis and flag inconsistent quotes."
description_zh: "按净基差筛选最廉交割候选券，保留并列，排除非正转换因子与跨日报价。"
---
# 国债期货最廉交割券筛选

适用于人工准备好可交割券清单后复核报价、融资成本和票息影响。
仅作辅助筛选，须人工复核，不构成最终审计结论或交易建议。
不验证交割资格、合约条款或数据来源，不推算应计利息、税费及持有期。
未确认参数均为拟议 / PENDING_POLICY_PARAM，无额外政策阈值。

## 使用示例

在技能目录运行，使用 Python 3.10+ 标准库。将下方 JSON 保存为 `input.json`。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "futures_date": "2026-06-10",
  "futures_quote": 100.50,
  "bonds": [
    {"id":"甲","quote_date":"2026-06-10","clean_price":"99.595","conversion_factor":"0.99","carry_cost":"0.20","coupon_income":"0.35"},
    {"id":"乙","quote_date":"2026-06-10","clean_price":"100.60","conversion_factor":"1","carry_cost":"0.20","coupon_income":"0.35"}
  ]
}
```

甲的折算期价为 99.4950，乙为 100.5000。两券毛基差均为 0.1000，
净融资成本均为 -0.1500，净基差均为 -0.0500，并列第一，退出 0。

`--demo` 与 `--input 路径` 必选其一。`--format json|md` 默认 json。
正常返回 0，指定 `--strict-exit` 且出现 CRITICAL 时返回 2，仍输出报告。
演示包含两项冲突。输入或参数无效时向标准错误输出错误信息，返回 1。

## 输入约定

UTF-8 JSON 对象，允许 BOM。所有字段必填，拒绝额外字段及重复键。
数值允许 JSON 数字或普通十进制字符串，可带前导负号，整数部分 1 至 30 位，
可选小数部分 1 至 18 位，仅 ASCII 数字。拒绝空白、布尔、指数和非有限值。负零归零。
日期为有效公历 YYYY-MM-DD。价格、成本和收入均按每百元面值计，持有区间须由用户统一。

|位置|字段|含义|
|---|---|---|
|根|futures_date|期货报价日期|
|根|futures_quote|期货报价|
|根|bonds|非空现券对象数组|
|每券|id|唯一、区分大小写，1 至 64 字符，首字符限 ASCII 字母、数字或 U+4E00 至 U+9FFF 汉字，后续还允许点、下划线和短横线|
|每券|quote_date|现券报价日期|
|每券|clean_price|现券净价|
|每券|conversion_factor|转换因子，无量纲|
|每券|carry_cost|持有期融资成本|
|每券|coupon_income|持有期票息收入|

## 规则与边界

|比较项|小于|等于|大于|
|---|---|---|---|
|期货报价或净价与零|输入无效|输入无效|接受|
|成本或票息与零|输入无效|接受|接受|
|转换因子与零|NONPOSITIVE_FACTOR|NONPOSITIVE_FACTOR|通过|
|现券日与期货日|MIXED_DATES|通过|MIXED_DATES|
|净基差与其他券净基差|靠前|并列|靠后|

两类冲突均为 CRITICAL，可同时触发。仅排除冲突券，剩余排名仅供复核。
折算期价 = 期货报价 × 转换因子。毛基差 = 净价 − 折算期价。
净融资成本 = 融资成本 − 票息收入。净基差 = 毛基差 + 净融资成本。
按未舍入结果升序，允许负值，并列按输入顺序，名次如 1、1、3。

## 输出结构

JSON 根对象包含以下字段，Markdown 展示对应内容。

- `title`、`policy`、`disclaimer` 为标题、拟议标记、人工复核声明字符串。
- `futures_date`、`futures_quote` 为日期和未舍入的普通十进制报价字符串。
- `ranking` 为数组，每项含整数 `rank`、字符串 `id` 和四个十进制字符串
  `converted_quote`（折算期价）、`gross_basis`（毛基差）、`net_financing`（净融资成本）、
  `net_basis`（净基差），分别按 ROUND_HALF_UP 保留四位，舍入为零时去负号。
- `cheapest_ids` 为排名第一的全部 ID 字符串数组。无合格券时两个排名相关数组均为空。
- `alerts` 为冲突数组，每项含字符串 `level`（CRITICAL）、`id`、`code`（见边界表）、`message`。无冲突时为空。

## 资源索引

- `engine.py` 提供计算、输入校验及报告输出。
- `test_engine.py` 包含单元测试和命令行验证。
- `SKILL.md` 记录接口与示例。
