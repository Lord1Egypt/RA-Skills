---
name: equity-method-losses
display_name: "权益法超额亏损恢复核算"
version: "1.0.0"
description: "Track attributable results, suspended losses and recovery under a carrying amount cap."
description_zh: "按固定持股比例逐月计算应享损益，限制亏损确认，并在盈利时先弥补未确认亏损。"
---
# 权益法超额亏损恢复核算

适用于单项投资的分期损益复核。本工具仅辅助核算，不构成最终审计结论或入账依据。
假设持股比例不变，仅考虑投资账面金额，不考虑其他长期权益、额外义务、减值、分红和持股变动。使用者需自行确认适用性并提供已调整的损益。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 `input.json`（可带 BOM）。

```json
{
  "opening_investment": "30000",
  "opening_suspended": 0,
  "ownership": 0.30,
  "periods": [
    {"period": "2025-01", "result": -40000},
    {"period": "2025-02", "result": -80000},
    {"period": "2025-03", "result": 10000},
    {"period": "2025-04", "result": 25000}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

示例与演示结果相同。第二期新增未确认亏损 6000.00 元，第三期弥补 3000.00 元，第四期弥补余款后确认收益 4500.00 元。累计确认损益 -25500.00 元，期末投资 4500.00 元，期末未确认亏损 0.00 元。

- `--demo` 与 `--input <路径>` 必选其一，`--input -` 从标准输入读取 UTF-8 JSON。
- `--format md|json` 默认 md，`-h` 或 `--help` 查看帮助。
- 默认成功返回 0。加 `--strict-exit` 后任一期有 CRITICAL 返回 2（即使后来已弥补），仅 WARNING 或无提示返回 0。输入或参数错误返回 1，错误写入标准错误。

## 输入

对象字段全部必填，拒绝重复或额外字段。金额单位为元。数值可用 JSON 数字或等价十进制字符串，整数部分 1 至 30 位，可带负号和 1 至 12 位小数。禁止多余前导零、空白、指数、非有限值、布尔值和控制字符。

|字段|约束|
|---|---|
|opening_investment|期初投资账面金额，非负|
|opening_suspended|期初未确认亏损，非负，不能与期初投资同时为正|
|ownership|固定持股比例，(0, 1]，如 0.30 表示 30%|
|periods|非空对象数组，按期间严格递增，允许跳月，不自动补期|
|periods[].period|唯一期间字符串 YYYY-MM，年份 0001 至 9999，月份 01 至 12|
|periods[].result|当期被投资方损益，正为盈利，负为亏损|

## 规则与边界

应享损益等于当期损益乘持股比例。下表中 B、S 分别为当期期初投资和未确认亏损，L 为应享亏损绝对值，P 为应享盈利。

|条件|确认损益|期末投资|期末未确认亏损|
|---|---:|---:|---:|
|L < B|-L|B−L|S|
|L = B|-B|0|S|
|L > B|-B|0|S+L−B|
|P < S|0|B|S−P|
|P = S|0|B|0|
|P > S|P−S|B+P−S|0|
|应享损益为零|0|B|S|

期末余额转入下期。预警阈值为**拟议 / PENDING_POLICY_PARAM**。新增未确认亏损大于零触发 CRITICAL（NEW_EXCESS），否则期末未确认亏损大于零触发 WARNING（OUTSTANDING）。每期最多一条，提示用于复核。
Decimal 全精度滚存、合计和判断，仅报告金额按 ROUND_HALF_UP 保留两位。微额变动可能显示为 0.00，逐行显示值之和可能与合计相差分位，续算请使用原始数据。

## 输出

JSON 顶层对象除两个数组外均为字符串。金额固定两位小数，负零显示为 0.00。

- `title` 标题，`policy` 预警参数标记，`disclaimer` 辅助核算声明，`ownership` 去除小数尾零的持股比例。
- `opening_investment`、`opening_suspended` 为期初两项余额，`total_recognized` 为累计确认损益，`closing_investment`、`closing_suspended` 为最终两项余额。
- `periods` 为分期对象数组。各项均为字符串，包含 `period` 期间、`result` 被投资方损益、`attributable` 应享损益、`recognized` 确认损益、`added` 新增未确认亏损、`absorbed` 已弥补亏损、`closing_investment` 期末投资、`closing_suspended` 期末未确认亏损。
- `alerts` 为按期排列的提示对象数组，无提示时为空。每项含字符串 `period` 期间、`level` 等级、`code` 代码和 `message` 中文说明。

Markdown 展示相同的参数、分期核算表、汇总及复核提示。

## 资源索引

- `engine.py` 为 Python 3.10+ 标准库命令行引擎。
- `test_engine.py` 为 unittest 边界及命令行测试。
- `SKILL.md` 为输入输出约定与核算示例。
