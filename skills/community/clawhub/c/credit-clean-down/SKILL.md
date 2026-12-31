---
name: credit-clean-down
display_name: "授信连续清偿期核验"
version: "1.0.0"
description: "Check consecutive days of net credit use at or below a proposed ceiling."
description_zh: "按日扣除可排除分项，逐窗口核验最长连续清偿天数、首次达标区间和天数缺口。"
---
# 授信连续清偿期核验

用于授信台账复核。上限、窗口及要求天数均为**拟议 / PENDING_POLICY_PARAM**，无默认业务阈值。
仅作辅助核验，不构成最终审计结论。使用方须确认合同口径、分项排除资格和原始数据真实性。

## 使用示例

从仓库根目录运行。将下方 JSON 存为当前目录的 `input.json` 即可复核示例。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md`，默认 md。
有效输入默认退出 0，加 `--strict-exit` 后任一窗口 CRITICAL 退出 2，否则退出 0。
参数或输入无效时退出 1，错误写入标准错误流。演示包含一个通过窗口和一个未通过窗口。

```json
{
  "ceiling": "100.00",
  "daily": [
    {"date": "2028-02-28", "draw": 130, "excluded": 30},
    {"date": "2028-02-29", "draw": "99.995", "excluded": 0},
    {"date": "2028-03-01", "draw": 101, "excluded": 0}
  ],
  "windows": [
    {"id": "W1", "start": "2028-02-28", "end": "2028-03-01", "required_days": 2}
  ]
}
```

此例总评 PASS，最长连续 2 天，首次达标为 2028-02-28 至 2028-02-29，缺口 0 天。最后一天超限不取消既有达标区间。

## 输入约定

UTF-8 JSON 对象，可带 BOM。示例中的所有层级均为固定必填字段，禁止多余字段和重复键。

- `ceiling` 为全局净用信上限。金额统一使用同一币种及单位。
- `daily` 为非空数组。每项的 `date` 为自然日，`draw` 为当日用信余额，`excluded` 为其中已核实可排除的分项余额合计，无扣除填 0。全表按日连续升序，含周末，禁止重复、缺日及倒序。
- `windows` 为非空数组。每项的 `id` 区分大小写且唯一，限 1 至 64 个英文字母、数字、下划线、短横线或汉字（U+4E00 至 U+9FFF）。`start` 和 `end` 含首尾，起日不得晚于止日，须在日历内。窗口按起日非递减排列，可重叠，各自重新计数。`required_days` 为正整数值，不得超过窗口天数。
- 日期均为 YYYY-MM-DD。数值接受普通非负 JSON 数字或十进制字符串，整数部分最多 60 位，小数部分最多 30 位。负零按零处理。拒绝布尔值、指数、非有限数、空白和控制字符。

## 判定边界

|条件|处理|
|---|---|
|排除额超过用信额|输入无效，等额则净额为零|
|用信额减排除额小于或等于上限|连续天数加一|
|净额大于上限|当前连续天数清零，保留历史最长值|
|最长连续天数小于要求|CRITICAL，缺口为要求减最长值|
|最长连续天数等于或大于要求|PASS，记录首次达到要求的最短区间，缺口为零|

先以 Decimal 原值判断，金额仅在输出时按 ROUND_HALF_UP 保留两位。显示金额相同也可能有不同判定。缺口只衡量历史最长连续期与要求之差，不能预测未来还需几天。

## 输出字段

JSON 根对象含以下字段，Markdown 按窗口和逐日明细展示相同结论。

- `title` 技能标题，`policy` 为“拟议 / PENDING_POLICY_PARAM”，`disclaimer` 为辅助核验声明，`ceiling` 为上限金额字符串，`status` 在任一窗口 CRITICAL 时为 CRITICAL，否则为 PASS。
- `windows` 数组按输入顺序返回 `id`、`start`、`end`、`required_days`、`longest_days`（最长连续天数）、`first_span`（含 `start`、`end` 的首次达标日期对象，未达标为 null）、`missing_days`（缺口）和 `status`（PASS 或 CRITICAL）。天数均为 JSON 整数。
- `daily` 数组逐日返回 `date`、金额字符串 `draw`、`excluded`、`net`（净额）及布尔值 `within_ceiling`（净额是否不超过上限）。

## 资源索引

- `engine.py` 提供离线 CLI、脱敏演示和报告。
- `test_engine.py` 覆盖计算边界、输入校验、文档示例和退出码。
