---
name: grid-harmonic-distortion
display_name: "电网谐波畸变分量核算"
version: "1.0.0"
description: "Calculate THD, TDD and ranked squared RMS shares against proposed limits."
description_zh: "根据基波、需量参考值和各次谐波有效值计算畸变率，核对拟议限值并排序分量贡献。"
---
# 电网谐波畸变分量核算

适用于复核同一测量口径下的谐波读数。所有限值均为**拟议 / PENDING_POLICY_PARAM**，
无内置合规标准。仅作辅助核算，不能替代测量复核或最终审计。

## 使用示例

在技能目录内运行，Python 3.10+，仅用标准库。将以下脱敏输入保存为 `input.json`。

```json
{
  "fundamental_rms": 100,
  "demand_reference": 125,
  "harmonics": [{"order": 5, "rms": 3}, {"order": 7, "rms": 4}],
  "thd_limit_pct": "4.5",
  "tdd_limit_pct": 4
}
```

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format` 可选 `md`（默认）或 `json`。
`-h` 或 `--help` 查看帮助。示例与演示相同，平方和 25，合成有效值 5，
THD 为 5% 且超限，TDD 为 4% 且未超限。7 次占 64%，5 次占 36%。
两条命令分别退出 0 和 2。

## JSON 输入

UTF-8 对象，以下字段全部必填。各层拒绝重复键和额外字段。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，如有小数则为 1 至 18 位。
仅用 ASCII 数字，拒绝布尔值、空白、控制字符、正号、指数和非有限数。负零归零。

|字段|约束|
|---|---|
|fundamental_rms|基波有效值 F，正数|
|demand_reference|需量参考值 D，正数，与所有有效值同单位|
|harmonics|数组，每项仅含 order 和 rms。空数组表示确认无谐波|
|order|数值为整数且 ≥ 2，按数值唯一|
|rms|该次有效值，非负|
|thd_limit_pct、tdd_limit_pct|各指标拟议限值，非负，4 表示 4%|

## 规则与边界

令 S 为各次 rms 平方之和，H = √S。THD = 100 × H / F，TDD = 100 × H / D。
对分母 B 和限值 L 比较 10000 × S 与 (B × L)²，避免显示舍入影响判定。

|条件|结果|
|---|---|
|指标 < 或 = 限值|该项无告警|
|指标 > 限值|该项 CRITICAL，指定 `--strict-exit` 时退出 2|
|S = 0|两指标和各项占比均为零，空谱返回空排名|
|非法输入、重复次数、参数错误或文件不可读|标准错误输出诊断，退出 1|

其余成功执行退出 0。仅处理提供的分量，不判断采样完整性、仪表精度或参考值适用性。

## JSON 输出

|字段|类型与含义|
|---|---|
|policy、disclaimer|字符串，拟议限值标记与辅助工具声明|
|fundamental_rms、demand_reference、thd_limit_pct、tdd_limit_pct|规范化输入数值字符串|
|sum_squared、harmonic_rms|平方和 S、合成有效值 H 的字符串|
|thd_pct、tdd_pct|两项百分数的字符串|
|ranking|数组，每项含整数 order、字符串 rms、rms_squared（平方值）、share_pct（100 × 平方值 / S）|
|alerts|数组，按 THD、TDD 顺序仅列超限项。每项含字符串 level（CRITICAL）、code（THD_EXCEEDED 或 TDD_EXCEEDED）、message（中文说明）|

按未舍入平方值降序，同值按次数升序。合成有效值、两项畸变率和占比使用
ROUND_HALF_UP 保留六位小数，占比之和可能有尾差。其余数值精确输出。

## 资源索引

- `engine.py` 提供命令行、核算和报告。
- `test_engine.py` 提供边界、文档示例和命令行回归测试。
