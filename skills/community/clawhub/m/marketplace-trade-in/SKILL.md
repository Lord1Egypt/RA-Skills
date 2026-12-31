---
name: marketplace-trade-in
display_name: "以旧换新残值保底结算"
version: "1.0.0"
description: "Calculate per-item trade-in floors, supplier upside, top-ups and recoveries."
description_zh: "逐件扣除翻新费，计算保底和超额分成，核对暂抵后的补付与追回。"
---
# 以旧换新残值保底结算

适用于旧件转售收入已知、需要逐件核销暂抵额的场景。仅作辅助测算，不构成最终审计结论或付款指令。
等级清单、保底和分成均为 **拟议 / PENDING_POLICY_PARAM**，由使用方确认。工具不鉴定等级、不估价、不校验合同真实性。

## 使用示例

Python 3.10+，仅标准库。在仓库根目录运行，第二条演示命令预期返回 2。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

第三条命令的 input.json 内容如下。

```json
{
  "known_grades": ["A", "B"],
  "items": [
    {"id":"T-01","grade":"A","resale":"980.01","refurbishment":80,"floor":500,"upside_share":"0.5","provisional_credit":550},
    {"id":"T-02","grade":"B","resale":450,"refurbishment":50,"floor":500,"upside_share":"0.25","provisional_credit":560}
  ]
}
```

首件应付 700.01 元，补付 150.01 元。次件应付 500.00 元，追回 60.00 元。合计应付 1200.01 元、暂抵 1110.00 元，无预警。

- `--demo` 与 `--input <路径>` 必选其一。输入为 UTF-8 JSON，可带 BOM。
- `--format json|md` 默认为 md。`-h` 或 `--help` 显示帮助。
- 成功生成报告返回 0。启用 `--strict-exit` 后有 CRITICAL 返回 2，只有 WARNING 或无告警仍返回 0。
- 参数、文件、编码、结构或数值格式错误返回 1，错误写入标准错误流。

## 输入约束

对象字段全部必填，不接受额外字段或重复键。根对象仅含两个非空数组。

- `known_grades` 为不重复的等级字符串清单，区分大小写，完全匹配。
- `items` 每项为一件旧物，字段如下。

|字段|含义|
|---|---|
|id|批内唯一的字符串编号|
|grade|该件等级字符串|
|resale|该等级旧件实际转售收入|
|refurbishment|该件翻新费|
|floor|供应商保底额|
|upside_share|供应商超额分成比例，0.4 表示 40%|
|provisional_credit|已暂抵给供应商的金额|

编号和等级（含清单中的等级）必须为非空字符串，禁止首尾空白。任意位置均禁止 Unicode 控制符（Cc，含 C0、DEL、C1）、格式字符（Cf，含零宽空格 U+200B）、代理码（Cs）、行分隔符（Zl）和段分隔符（Zp）。
编号按原文精确去重，区分大小写，不做 Unicode 归一化。重复编号或非法字符使整批输入无效，返回 1 且不输出报告。例如，`X` 和 `X\u200b` 同批提交时，后者含非法格式字符，单独提交也会被拒绝。

数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 32 位 ASCII 数字，可带前置负号及小数部分。
禁止布尔值、指数、非有限数、百分号和空白。金额均为非负元，最多两位小数，比例最多十二位小数。负零按零处理。

## 规则与边界

逐件以 Decimal 计算净额 = 转售收入 − 翻新费。正超额 = max(净额 − 保底, 0)。
应付 = 保底 + 正超额 × 分成比例，按 ROUND_HALF_UP 舍入到分后再减暂抵额。

|条件|处理|
|---|---|
|等级不在清单中|CRITICAL / UNKNOWN_GRADE|
|比例 < 0 或 > 1|CRITICAL / INVALID_SHARE，即使没有超额也暂停|
|比例 = 0 或 = 1|分别不分超额、全分超额|
|净额 < 0 且未暂停|WARNING / NEGATIVE_NET，保底仍有效|
|净额低于或等于保底|应付保底|
|净额高于保底|仅对超出部分分成|
|应付减暂抵为正、零、负|分别补付、两项为零、追回差额绝对值|

同件两种 CRITICAL 可并报。暂停件仍展示净额及正超额，应付、补付、追回为 null，全部汇总均排除该件。
按件汇总已舍入金额，补付和追回不跨件抵消。全部暂停时合计为零。

## 输出

JSON 根对象包含以下字段。金额为固定两位小数字符串，比例为去掉小数末尾零的十进制字符串。

|字段|结构|
|---|---|
|title、policy、disclaimer|标题、拟议标记、辅助工具声明，均为字符串|
|known_grades|原等级清单|
|items|按输入顺序保留七个输入字段，增加 net 净额、excess 正超额、payable 应付、top_up 补付、recovery 追回|
|totals|对象，含 payable、provisional_credit、top_up、recovery|
|alerts|数组，每项含字符串 id、level、code、message，分别为编号、级别、规则码、说明，无告警为空数组|

Markdown 展示同一口径的汇总、逐件明细和风险提示，空结算值显示为“暂停”。

## 资源索引

- `engine.py` 命令行入口与脱敏演示。
- `test_engine.py` 边界、异常、文档示例与命令行测试。测试在进程内调用入口，使用内存模拟输入文件，不启动子进程或创建临时目录。
