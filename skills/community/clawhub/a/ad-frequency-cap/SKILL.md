---
name: ad-frequency-cap
display_name: "广告滚动频控库存回放"
version: "1.0.0"
description: "Replay anonymous ad opportunities by audience and estimate suppressed inventory at each event's CPM."
description_zh: "按匿名受众回放滚动频控，核对接纳顺序、抑制次数和机会估值。"
---
# 广告滚动频控库存回放

适用于离线复核广告机会日志、试算窗口和频次上限。窗口与上限均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助回放，机会估值不代表实际损失，结果不构成最终审计结论。

## 使用示例

在仓库根目录运行。将下方 JSON 另存为 UTF-8 文件 `events.json`。

```json
{
  "window_seconds": "60",
  "cap": 1,
  "events": [
    {"timestamp": 0, "sequence": 2, "audience_id": "A", "cpm": "25.50"},
    {"timestamp": 0, "sequence": 1, "audience_id": "A", "cpm": 20},
    {"timestamp": 60, "sequence": 3, "audience_id": "A", "cpm": 15}
  ]
}
```

```powershell
python -X utf8 scripts/engine.py --input events.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

文件示例按序号 1、2、3 处理，接纳 2 次、抑制 1 次、隔离 0 条，估值 0.03 元，仅 WARNING，退出 0。
内置演示另含重复序号，严格模式退出 2。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 报告写入标准输出，默认退出 0。`--strict-exit` 遇 CRITICAL 返回 2，无告警或仅 WARNING 返回 0。
- 参数、文件或结构无效时返回 1，错误写入标准错误，无报告。

## JSON 输入

所有字段必填，拒绝多余字段和重复键。数值可用 JSON 数字或普通十进制字符串，
可带负号，整数部分 1 至 30 位，可选小数部分 1 至 18 位，仅 ASCII 数字。
拒绝指数、空白、布尔值及非有限值。负零按零处理。

|层级|字段|约束|
|---|---|---|
|根对象|window_seconds|滚动窗口秒数，允许小数，非正触发严重告警|
|根对象|cap|每个受众的正整数上限|
|根对象|events|非空对象数组，按 timestamp 非递减排列|
|事件|timestamp|同一起点的非负秒数，允许小数|
|事件|sequence|全局唯一的非负整数序号，同秒按数值升序|
|事件|audience_id|区分大小写的匿名字符串，1 至 64 个英文字母、数字、下划线或连字符，可重复|
|事件|cpm|该事件每千次机会的非负价格，单位元|

## 判定与边界

|条件|处理|
|---|---|
|时间倒退、负价格、负序号、负时间或非法上限|输入无效|
|窗口 ≤ 0|CRITICAL / NONPOSITIVE_WINDOW，停止整批回放|
|序号重复（含跨受众）|每个冲突序号报一次 CRITICAL / DUPLICATE_SEQUENCE，隔离该序号所有记录|
|已接纳时间 ≤ 当前秒数减窗口|从当前受众队列移除，恰在左边界也移除|
|已接纳时间 > 左边界|保留，含当前秒较小序号已接纳的记录|
|有效次数 < 上限|接纳并入队|
|有效次数 = 上限|抑制且不入队，整批报一次 WARNING / CAP_REACHED|
|有效次数 > 上限|从空队列开始且只在低于上限时入队，不可达|

抑制估值为该事件 cpm 除以 1000，接纳估值为零。使用 Decimal，逐条展示和整批合计分别按
ROUND_HALF_UP 保留两位，合计以未舍入值累加。隔离可能改变后续判定，部分回放仅供排查。
仅使用本批历史，无法识别跨标识的同一受众。请只输入脱敏标识。

## JSON 输出

- `skill_id` 固定为 `456_ad_frequency_cap`，`policy` 为拟议标记，`disclaimer` 为辅助声明，均为字符串。
- `window_seconds` 为普通十进制字符串，`cap`、`input_count` 为整数。状态 `status` 为 COMPLETE（完整）、PARTIAL（有隔离）或 BLOCKED（非正窗口，优先）。
- `alerts` 为对象数组，字段 `level`、`code`、`message` 均为字符串，级别与代码见上表。
- `summary` 含整数 `accepted`、`suppressed`、`excluded` 和两位金额字符串 `suppressed_value`。BLOCKED 时为 null。
- `decisions` 按回放顺序列出未隔离事件。每项含字符串 `timestamp`、`audience_id`、`cpm`，整数 `sequence`、`active_before`（过期处理后判定前次数），字符串 `decision`（ACCEPTED 或 SUPPRESSED）及两位金额字符串 `suppressed_value`。BLOCKED 时为空数组。

## 资源索引

- `engine.py` 提供命令行、演示数据与报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例与退出码。
