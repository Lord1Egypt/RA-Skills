---
name: loyalty-status-roll
display_name: "会员保级顺延积分核验"
version: "1.0.0"
description: "Check annual status tiers, one-year rollover, expirations and ledger discrepancies."
description_zh: "按连续年度复核会员达档、旧分优先抵扣、新分顺延及失效差异。"
---
# 会员保级顺延积分核验

用于单个会员的年末保级复算、积分清账与账面差异排查。全部门槛与上限均为**拟议 / PENDING_POLICY_PARAM**。
本辅助工具仅供复核，不构成最终审计结论或会员权益认定。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "opening_carry": "20",
  "tiers": [
    {"id": "银级", "threshold": 100, "carry_cap": 30},
    {"id": "金级", "threshold": 200, "carry_cap": 60}
  ],
  "years": [
    {"year": 2024, "earned": 105, "reported_carry": 25},
    {"year": 2025, "earned": 250, "reported_carry": 60, "reported_expired": 15},
    {"year": 2026, "earned": 40}
  ]
}
```

示例依次达到银级、金级、银级，顺延 25、60、0。第二年失效 15，只有警告，严格模式返回 0。
内置演示将第二年账面顺延和失效分别改为 75 和 0，触发两项冲突。

- 必选其一 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。`-h` 或 `--help` 查看帮助。
- 成功返回 0。启用 `--strict-exit` 且出现 CRITICAL 返回 2，仍输出报告。输入或参数错误返回 1，错误写入标准错误。

## 输入

UTF-8 JSON 对象，可带 BOM。只接受以下字段，禁止重复键。除注明可选外均必填。

|位置|字段和约束|
|---|---|
|根|opening_carry 为首年期初积分，tiers 和 years 均为非空数组|
|tiers 每项|id 为区分大小写的唯一字符串，1 至 40 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字。threshold 为门槛，carry_cap 为该档顺延上限|
|years 每项|year 为 1000 至 9999 的 JSON 整数，earned 为本年新赚积分。reported_carry、reported_expired 分别为可选的账面年末顺延、总失效积分|

积分、门槛和上限接受非负 JSON 数字或同格式字符串，整数部分最多 40 位，小数最多 12 位。
只接受普通十进制，无多余前导零、空白、加号、指数、布尔或非有限值。负零归零。

## 规则与边界

|条件|处理|
|---|---|
|门槛相等或倒序，年度重复、倒序或跳年|拒绝输入|
|期初加新赚低于首档|等级为空，门槛及上限按 0 处理，全部失效。可配置零门槛基础档|
|可用积分等于或超过门槛|取已达最高档，仅扣该档门槛|
|期初低于、等于、高于门槛|依次为新分补差、恰好用完、期初余量失效|
|未用新分低于、等于、高于上限|依次为全额顺延、恰好封顶、超出部分失效|
|账面值缺省、相等、有差异|依次为跳过该项、通过、CRITICAL。下一年始终使用核算顺延|

每年可用 = 扣期初 + 扣新赚 + 总失效 + 顺延。顺延仅有效一年。全程 Decimal 原值计算和比对。
首年期初视为上年合法顺延，无法验证其来源。各年共用同一套等级规则，不处理年中变更或其他权益。

## 输出

JSON 根字段为 title（标题）、policy（参数标记）、disclaimer（用途限制）、years（年度数组）、alerts（提示数组）。
Markdown 呈现同一明细，缺省账面值用破折号表示。

|years 每项字段|含义|
|---|---|
|year、tier_id|年度整数、等级字符串或 null|
|opening_carry、earned、available|期初、新赚、可用合计|
|threshold、carry_cap|选中档门槛及上限|
|used_opening、used_fresh|抵扣的期初、新赚积分|
|expired_opening、expired_fresh、expired|期初失效、新赚失效、总失效|
|carry|顺延至下一年|
|reported_carry、reported_expired|仅在对应输入存在时输出|

积分字段均为十进制字符串，独立按 ROUND_HALF_UP 保留至多两位小数并去尾零。显示值相加可能有舍入差。
alerts 每项含 year（整数）、level、code、message（后三项为字符串）。提示文字保留精确值。
总失效大于零产生 WARNING / UNITS_EXPIRED。顺延或失效不符分别产生 CRITICAL / CARRY_CONFLICT 或 CRITICAL / EXPIRED_CONFLICT。

## 资源索引

- `engine.py` 提供本地 CLI、核算和报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
