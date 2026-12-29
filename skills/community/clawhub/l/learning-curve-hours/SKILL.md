---
name: learning-curve-hours
display_name: "批次学习曲线工时核价"
version: "1.0.0"
description: "Estimate incremental labor hours for repeat orders using a cumulative average learning curve and flag invalid doubling ratios."
description_zh: "用于重复生产、追加订单的工时核价，根据首件工时和倍增比测算增量工时，标记越界批次。"
---
# 批次学习曲线工时核价

仅作辅助测算，不构成最终核价或审计结论。适用于工艺和作业条件稳定的重复生产。
各批次独立，需自行提供各自的已完成量。模型不推断实际生产记录，不含工价、停机或换线成本。

## 使用示例

在仓库根目录运行，需 Python 3.10+。将下方示例保存为 UTF-8 文件 `input.json`。

```json
{
  "batches": [
    {
      "id": "装配-A",
      "first_unit_hours": "12.5",
      "doubling_ratio": "0.8",
      "completed_units": 4,
      "ordered_units": 4
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件得到指数 `-0.32192809`，累计工时从 `32.00` 增至 `51.20`，增量为 `19.20`，退出码 0。
演示额外包含倍增比为 0.5 的冲突批次。

`--input <path.json>` 与 `--demo` 必选其一。可选 `--format json|md`，默认 md。
默认成功生成报告返回 0。加 `--strict-exit` 后，有 CRITICAL 返回 2，其余返回 0。
参数、文件或输入结构无效时向标准错误输出提示，返回 1，不生成报告。`-h` 或 `--help` 显示帮助。

## 输入与边界

顶层仅含非空数组 `batches`。批次仅含下列必填字段。拒绝重复 JSON 键。
字段名和字符串值均不得含控制字符（U+0000 至 U+001F、U+007F 至 U+009F），即使使用 JSON 转义也会拒绝。

|字段|规则|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|first_unit_hours|首件工时 H，必须大于 0|
|doubling_ratio|累计产量翻倍后的平均单位工时与原平均单位工时之比 r，按小数输入|
|completed_units|起点件数 C，非负整数|
|ordered_units|新增件数 Q，非负整数，允许为 0|

数值接受 JSON 数字或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串，最长 66 字符，
最多 64 位有效数字（含小数末尾零）。拒绝布尔值、科学计数法、非有限数及空白。负零归零。

倍增比阈值为 **拟议 / PENDING_POLICY_PARAM**。

|条件|处理|
|---|---|
|r < 0.5 或 r = 0.5|CRITICAL，暂停该批次测算|
|0.5 < r < 1|按学习曲线计算|
|r = 1|线性累计，增量为 H × Q|
|r > 1|CRITICAL，暂停该批次测算|

指数 b = ln(r) / ln(2)。T(0) = 0，正件数的累计工时 T(n) = H × n^(1+b)。
增量为 T(C+Q) − T(C)。当 r = 1 时，b = 0，直接按件数乘以 H。
当 0.5 < r < 1 时，先算 t = ln(2r) / ln(2)，再取 b = t − 1。
整次翻倍时从 H 开始连乘 k 次 2r，得到 T(2^k)。其他正件数使用 T(n) = H × exp(t × ln(n))。

每批从 160 位 Decimal 有效数字开始，分别向下、向上舍入计算上下界。
ln 和 exp 的结果向两侧各扩一个相邻可表示数，除法的分母取相反方向的界。
增量下界用期末下界减期初上界，上界用期末上界减期初下界。
指数按 8 位小数、两项累计工时和增量工时按 2 位小数分别以 ROUND_HALF_UP 舍入。
若任一项的上下界舍入结果不同，则将该批计算精度翻倍重算，直至全部一致。
增量在累计工时舍入到 2 位小数前求差，因此显示的端点相减可能有尾差。

## Markdown 输出

批次测算表和风险提示中的批次 ID 均以行内代码显示，保留下划线等原始字符。
例如 `A` 与 `_A_` 是两个不同的批次。无冲突时，风险提示显示无预警。

## JSON 输出

- `policy` 为拟议标记，`ratio_rule` 为倍增比条件，`disclaimer` 为辅助工具声明，均为字符串。
- `batches` 按原序保留五个输入字段，数值转普通十进制字符串并去掉多余小数零。
  `end_units` 为 C+Q 的整数字符串。另含 `exponent`（8 位小数）、
  `start_hours`、`end_hours`、`incremental_hours`（工时均为 2 位小数），
  这四项正常时为字符串，越界时均为 null，Markdown 用破折号表示。
- `alerts` 为数组，无冲突时为空。每条含批次 `id`、`level`（CRITICAL）、
  `code`（RATIO_OUT_OF_RANGE）及中文 `message`，均为字符串。

## 资源索引

- `engine.py` 提供命令行、计算及报告。
- `test_engine.py` 验证边界、示例、输入校验与退出码。
