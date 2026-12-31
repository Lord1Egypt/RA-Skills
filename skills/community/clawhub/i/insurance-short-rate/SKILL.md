---
name: insurance-short-rate
display_name: "保单短期退保费率结算"
version: "1.0.0"
description: "Estimate earned premium, refunds and receivables using inclusive short-rate bands."
description_zh: "按短期费率表逐单测算退保应退或应收金额，检查档位顺序和天数覆盖。"
---
# 保单短期退保费率结算

适用于退保试算和收付核对。档位上限、比例和最低已赚保费均为**拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，不构成最终审核或结算依据，请核对保单条款与实收记录。
不推断生效日期、计日口径、税费或合同有效性。

## 使用示例

在技能目录运行，示例输入保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 开启后任一 CRITICAL 返回 2，演示含此情形。正常或仅 WARNING 返回 0，
未开启时有效输入均返回 0。参数、文件或输入无效时整批返回 1，错误写入标准错误。

```json
{
  "policies": [
    {
      "id": "示例甲",
      "written_premium": "1200.00",
      "elapsed_days": 30,
      "bands": [
        {"upper_days": 30, "earned_fraction": 0.15},
        {"upper_days": 60, "earned_fraction": "0.25"}
      ],
      "minimum_earned": "200",
      "paid_amount": "900"
    }
  ]
}
```

示例命中 30 天档，比例 0.15，比例计算值 180 元，应用最低额后已赚 200.00 元，应退 700.00 元，应收 0.00 元，无预警。

## 输入约定

UTF-8 JSON（允许 BOM）。各层字段均必填且仅允许示例所示字段，禁止重复键。
根对象 policies 为非空数组，每项为保单对象。

|字段|类型与含义|
|---|---|
|id|批内唯一、区分大小写的字符串，1 至 64 个 ASCII 字母、数字、短横线、下划线或 U+4E00 至 U+9FFF 汉字|
|written_premium|签单保费（元）|
|elapsed_days|已过整数天数，允许第 0 天|
|minimum_earned|最低已赚保费（元）|
|paid_amount|实付金额（元），允许多付|
|bands|非空档位对象数组，按输入顺序检查|
|bands[].upper_days|含当日的整数天数上限|
|bands[].earned_fraction|已赚比例，含 0 和 1，使用小数比例|

数值接受 JSON 数字或十进制字符串，均非负，负零归零。字符串格式为
`-?[0-9]{1,40}(?:\.[0-9]{1,30})?`，数字同样限制整数和小数位数。
天数允许零小数尾。拒绝布尔值、非有限数、指数形式及空白字符。

## 规则与边界

|条件|处理|
|---|---|
|相邻上限相等或下降，或比例下降|全表检查，NONMONOTONE_BANDS，CRITICAL，暂停该单。比例相等允许|
|已过天数小于或等于上限|从首档开始取首个覆盖档，不插值|
|超过当前上限|继续找下一档。所有档均不覆盖时 UNCOVERED_DAYS，CRITICAL，暂停该单|
|最低额高于签单保费|可结算时提示 MINIMUM_CAPPED，WARNING，按签单保费封顶|
|实付大于、等于、小于已赚|依次为退差额、两项为零、收差额|

已赚 = min(签单保费, max(最低额, 签单保费 × 命中比例))。
用未舍入的实付减已赚拆分差额，最终各金额单独按 Decimal ROUND_HALF_UP 保留两位，
存在不足一分的输入或计算值时，显示值相减可能有一分差异。

## JSON 输出

根对象含 skill_id（461_insurance_short_rate）、policy（拟议标记）、disclaimer（辅助声明）
三个字符串及 results（按输入顺序的数组）。每项含以下字段。

- id、elapsed_days 为字符串，天数无小数尾。
- alerts 为数组，元素含 level（WARNING 或 CRITICAL）、code（见边界表）、message（中文说明），均为字符串。
- settlement 在暂停时为 null，否则为对象。upper_days 和 earned_fraction 为无多余小数尾的十进制字符串，
  earned（已赚）、refund（应退）、receivable（应收）为两位小数字符串，单位元。

## 资源索引

- `engine.py` 提供命令行、结算与报告。
- `test_engine.py` 覆盖档位边界、精度、异常输入及命令行。
