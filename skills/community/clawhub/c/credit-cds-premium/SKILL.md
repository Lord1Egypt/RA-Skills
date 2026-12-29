---
name: credit-cds-premium
display_name: "信用保护保费平价测算"
version: "1.0.0"
description: "Calculate a CDS par spread from survival nodes with end-period discounting and half accrual on default."
description_zh: "按存活率曲线逐期核对保护腿、折现年金和平价年费率，标记存活率上升及零年金。"
---
# 信用保护保费平价测算

用于复核给定曲线的信用保护保费。仅作辅助测算，不构成最终审计结论或交易建议。
未确认参数及政策阈值均标记为 **拟议 / PENDING_POLICY_PARAM**。本工具没有额外的市场预警阈值。

## 使用示例

将以下内容保存为 UTF-8 文件 `curve.json`（可带 BOM），在仓库根目录运行下方命令。

```json
{
  "initial_survival": 1,
  "recovery": "0.4",
  "periods": [
    {"id":"H1","end":6,"survival":0.98,"discount":"0.99","accrual":0.5},
    {"id":"H2","end":12,"survival":0.95,"discount":"0.97","accrual":0.5}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input curve.json --format json --strict-exit
python -X utf8 scripts/engine.py --input curve.json --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件的两期违约概率差为 0.02 和 0.03，保护腿现值合计 0.02934，折现年金合计 0.958075。
`--demo` 与 `--input <path.json>` 必选其一。内置演示第二期存活率上升。
`--format json|md` 默认 json。有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，否则退出 0。
无效输入或命令参数退出 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

## JSON 输入

所有字段必填，拒绝重复键和额外字段。数值接受 JSON 数字或同形字符串，整数和小数部分各最多 24 位。
只接受普通十进制写法，无前导加号、多余前导零、空白、指数、布尔值或非有限值。负零按零处理。

|字段|类型与边界|
|---|---|
|initial_survival|首期期初存活率，数值 [0,1]|
|recovery|全期统一回收率，数值 [0,1]|
|periods|非空对象数组，按时间输入|
|periods[].id|区分大小写的唯一字符串，1 至 64 个英文字母、数字、短横线或下划线|
|periods[].end|从起点算起的期末月数，正数且严格递增|
|periods[].survival|期末存活率，数值 [0,1]|
|periods[].discount|期末折现因子，正数，允许大于 1|
|periods[].accrual|本期计息年数，正数，由输入方按日计数规则提供|

## 计算规则与边界

按单位名义本金计算。每期取上期期末存活率作为期初值 S0，本期期末为 S1。
违约概率差 q = S0 − S1，保护腿现值 = discount × q × (1 − recovery)，
折现年金 = discount × accrual × (S1 + q / 2)。两腿均按期末折现，违约时计半期保费。
用保护腿现值之和除以折现年金之和得到平价年费率。

|条件|处理|
|---|---|
|S1 < S0|计入违约损失及半期应计|
|S1 = S0|违约项为零，保留存活付费|
|S1 > S0|CRITICAL，RISING_SURVIVAL，保留带符号的诊断值|
|总年金 = 0|CRITICAL，ZERO_ANNUITY，禁止除法|
|总年金 > 0 且无预警|输出费率，回收率为 1 时费率为零|

## JSON 输出

根对象的字段如下。计算值均为普通十进制字符串，明细和合计保留精确值并去除小数末尾零。

- `title`、`policy`、`disclaimer` 为标题、参数标记和辅助工具声明字符串。
- `recovery` 为回收率。`periods` 按输入顺序返回对象，每项含 `id`、`end`、`start_survival`（期初值）、`survival`、`discount`、`accrual`、`default_mass`（q）、`protection_pv`、`annuity`。
- `protection_pv` 和 `annuity` 为保护腿现值和折现年金合计。
- `par_spread` 为年费率小数，保留 8 位。`par_spread_bps` 为年费率乘 10000，保留 4 位。分别按 ROUND_HALF_UP 舍入。出现 CRITICAL 时两者均为 null，明细及合计仅供排查。
- `alerts` 为预警数组，无预警时为空。每项含字符串 `level`（CRITICAL）、`code`（见边界表）、`message`（中文说明）。

仅适用给定离散节点，不推导计息年数、不校准曲线、不处理前端付款或实际违约结算。

## 资源索引

- `engine.py` 离线命令行引擎和内置演示。
- `test_engine.py` 公式、输入边界、文档示例和命令行回归测试。
