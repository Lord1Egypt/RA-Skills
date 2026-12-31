---
name: ml-isotonic-calibration
display_name: "概率单调校准分块核算"
version: "1.0.0"
description: "Pool decreasing positive rates and measure weighted squared changes from original probability scores."
description_zh: "按分数归并加权样本，核算单调阶梯概率及相对原分数的加权平方变化量。"
---
# 概率单调校准分块核算

适用于已有分桶暴露权重和正例权重的概率校准复核。仅供辅助核算，不构成最终审计结论。
仅覆盖输入中出现的分数，不插值、不外推，也不验证样本代表性或模型上线效果。

## 使用示例

在技能目录使用 Python 3.10+ 标准库运行。将下方 JSON 保存为 `input.json` 即可复核演示。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json
```

```json
{
  "buckets": [
    {"id":"A","score":"0.6","exposure":10,"positive":2},
    {"id":"B","score":"0.2","exposure":4,"positive":4},
    {"id":"C","score":"0.2","exposure":6,"positive":4},
    {"id":"D","score":"0.9","exposure":10,"positive":9}
  ]
}
```

同分汇总后正例率依次为 0.8、0.2、0.9。前两项合并为 10/20，拟合概率为 0.5，
末块为 0.9。变化量合计为 10×0.3² + 10×0.1² = 1。触发一次 RATE_DECREASE。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
有效输入默认退出 0。加 `--strict-exit` 时有 CRITICAL 退出 2，仍输出完整报告，
无严重预警退出 0。参数、文件或输入错误均退出 1，错误写入标准错误。帮助用 `-h` 或 `--help`。

## 输入与边界

UTF-8 JSON 可带 BOM。根对象仅含 `buckets` 数组（1 至 1000 项）。每项须且仅含下表四个字段。
拒绝重复 JSON 键。数值接受 JSON 数字或同形字符串，整数部分 1 至 30 位，不允许多余前导零，
小数部分可选，若有须为 1 至 18 位。仅接受 ASCII 数字、可选负号及小数点。
拒绝布尔值、空白包裹、指数和非有限数。负零按零处理。

|字段|有效边界|越界处理|
|---|---|---|
|id|唯一可打印字符串，区分大小写，1 至 64 字符，无首尾空白|重复、控制字符或其他无效值均拒绝|
|score|0 ≤ 原始概率 ≤ 1|拒绝|
|exposure|暴露权重 > 0|拒绝|
|positive|0 ≤ 正例权重 ≤ exposure|拒绝|

同分先分别累加两种权重，按分数升序入栈。以正例权重除以暴露权重得到块正例率。
比较时使用交叉乘积，每次合并后回查前一块。

|左块正例率与右块比较|处理|
|---|---|
|小于|保留两块|
|等于|保留两块，无逆序|
|大于|合并权重重算概率，全表只报一次 CRITICAL|

逆序预警规则为 **拟议 / PENDING_POLICY_PARAM**，无额外业务阈值。同分内部的差异不单独触发预警。

## 输出

JSON 根对象含以下字段，Markdown 展示相同核算结果。

- `title`、`policy`、`disclaimer` 为标题、拟议标记、辅助核算声明字符串。
- `alerts` 为空数组或含一个对象，字段为 `level`（CRITICAL）、`code`（RATE_DECREASE）、`message`（中文说明）。
- `blocks` 为升序分块数组。每块含去重升序分数字符串数组 `scores`、汇总权重 `exposure` 和 `positive`、
  块内各分数共用的 `fitted_probability`，以及块内 `weighted_squared_change`。
- `weighted_squared_change` 为全表 Σ 暴露权重 × (拟合概率 − 原始分数)²，未除以总权重。

所有输出数值为普通十进制字符串，省略小数末尾零。分数和权重精确保留，概率和变化量按
ROUND_HALF_UP 保留至多 8 位小数。总计独立舍入，可能与已显示的各块之和略有差异。

## 资源索引

- `engine.py` 提供离线校准与报告命令。
- `test_engine.py` 提供回归测试，在本目录运行 `python -X utf8 -m unittest discover -v`。
