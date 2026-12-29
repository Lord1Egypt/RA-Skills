---
name: leave-service-tiers
display_name: "工龄跨档年假应计核算"
version: "1.0.0"
description: "Split service dates by tenure, prorate annual leave and flag overlapping tiers."
description_zh: "按实际年长分档折算年假，去重排除日期并检查工龄档位冲突。"
---
# 工龄跨档年假应计核算

适用于单段连续服务期的年度核对。全部阈值、额度和日期口径均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须人工复核，不构成最终审计结论。无内置法定档位，不判断排除事由、
实际休假余额或制度适用性。仅使用脱敏数据。

## 使用示例

在仓库根目录运行，要求 Python 3.10+，仅使用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

以下为 input.json 的完整内容。

```json
{
  "year": 2024,
  "start": "2024-01-01",
  "end": "2024-12-31",
  "tiers": [
    {"id": "A", "min_days": 0, "max_days": 60, "annual_grant": "5.00"},
    {"id": "B", "min_days": 60, "max_days": null, "annual_grant": 10}
  ],
  "exclusions": [{"start": "2024-02-29", "end": "2024-02-29"}]
}
```

A 档截至 2 月 29 日，有效 59 天。B 档从 3 月 1 日起，有效 306 天。
年度应计 (59 × 5 + 306 × 10) / 366，输出 "9.17"，无预警，退出 0。

- 必选且互斥的来源为 `--demo` 或 `--input <path.json>`（UTF-8，可带 BOM）。
- `--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 正常及仅 WARNING 返回 0。CRITICAL 默认返回 0，启用 `--strict-exit` 时返回 2。
  演示含重叠档位。参数、文件或数据错误均返回 1，错误写入标准错误流。

## 输入约定

示例中各层字段全部必填，不接受重复键或额外字段。

|字段|类型与约束|
|---|---|
|year|整数，1 至 9999|
|start、end|服务起止日，YYYY-MM-DD，含两端，起日不得晚于止日，可跨年|
|tiers|1 至 500 个档位对象，可乱序|
|tiers[].id|区分大小写的唯一字符串，1 至 48 个 ASCII 字母、数字、下划线或短横线|
|tiers[].min_days、max_days|非负整天，上限须大于下限，仅上限可用 null 表示无限|
|tiers[].annual_grant|非负十进制全年额度，单位天，业务合理性须人工确认|
|exclusions|排除区间数组，可为空。每项 start、end 同服务日期格式及顺序要求|

数值可用 JSON 数或十进制字符串，限 ASCII 数字，可带负号表示负零和带小数部分。
最多 64 字符、18 位小数，最大值 999999999999999999。整数字段接受整数值小数。
数值字段拒绝布尔值、科学计数法（JSON 数和字符串均拒绝）、非有限数及内嵌空白。
字段名和字符串值均不接受 C0（U+0000 至 U+001F）、DEL（U+007F）或 C1
（U+0080 至 U+009F）控制字符，包括经 JSON 转义后解码得到的控制字符。

## 规则与边界

工龄 d 为当天与服务起日相差的自然日数，首日为 0。仅处理服务期与目标年的交集。
排除区间裁至交集并取并集，不推迟跨档日期。无交集时有效天数为零。

|情形|处理|
|---|---|
|d 小于下限|未进入该档|
|d 等于下限或在档内|未排除则计入|
|d 等于或大于有限上限|离开该档，相邻档共用边界无冲突|
|配置范围相交，包括年度外及嵌套|CRITICAL / TIER_OVERLAP，保留独立试算，禁止相加，暂停年度合计|
|无冲突且有未匹配的未排除在职日|WARNING / TIER_GAP，缺口按零计|

按下限、ID 升序扫描，每个相交的新档报告已见档中上限最远的一档（无限优先，
上限相同取先遇到的档）。每档应计为全年额度乘以
该档有效天数再除以年长（365 或 366）。全年先加总各档乘积再除以年长。
分档与全年分别按 ROUND_HALF_UP 舍入至两位小数，分档展示值相加可能有尾差。

## JSON 输出

|字段|含义|
|---|---|
|skill_id、policy、disclaimer|字符串，依次为 412_leave_service_tiers、拟议政策标记、辅助复核声明|
|year、year_days、excluded_days|整数，年度、实际年长、年内在职排除天数|
|eligible_days、accrued_days|年度匹配有效天数（整数）、年度应计（十进制字符串），冲突时均为 null|
|tiers|排序后的分档对象数组，含下列字段|
|tiers[].id、min_days、max_days、annual_grant|原档位标识、整数下限、整数或 null 上限、额度字符串|
|tiers[].start、end|裁剪后排除前的分档起止日，YYYY-MM-DD，无交集均为 null|
|tiers[].excluded_days、eligible_days、accrued_days|档内排除天数、有效天数（整数）、独立应计字符串|
|alerts|对象数组，每项含字符串 level、code（见边界表）和中文 message，无提示为空数组|

十进制字符串去除小数末尾的零，零统一为 "0"。

## Markdown 输出

Markdown 展示同一批核算结果，表内的 null 显示为“—”。分档表和重叠提示均对
档位 ID 中的下划线加反斜线转义，JSON 的 id 和 message 保留原文。
例如将输入示例第二档的 id 改为 `_A_`、min_days 改为 59，启用 `--strict-exit`
返回 2。Markdown 源码中的 `\_A\_` 经 GFM 渲染后仍为 `_A_`，冲突提示为
`档位 A 与 _A_ 工龄范围重叠`。

## 资源索引

- `engine.py` 提供离线 CLI、演示数据和报告。
- `test_engine.py` 包含边界、文档示例和 CLI 回归测试，均在当前进程内运行。
