---
name: ml-conformal-interval
display_name: "分割共形预测区间校准"
version: "1.0.0"
description: "Calibrate scaled split conformal intervals and flag unbounded or overly wide forecasts."
description_zh: "使用留出集校准带尺度的双侧预测区间，识别无界和全宽超限。"
---
# 分割共形预测区间校准

适用于已有固定预测模型、独立留出校准样本和新点预测的场景。仅供辅助分析，不构成最终审计结论，也不保证单点覆盖。
误差比例和全宽上限均为拟议 / PENDING_POLICY_PARAM。工具不训练模型，也无法核验样本是否可交换、尺度是否泄漏真实值。
在校准与新样本可交换且评分规则预先固定时，理论区间的边际覆盖目标为至少 1−a。

## 使用示例

在仓库根目录运行，Python 3.10+，仅使用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

必选且互斥的输入方式为 `--demo` 和 `--input <path.json>`。可选 `--format json|md`，默认 md。
成功默认返回 0。使用 `--strict-exit` 时存在 CRITICAL 返回 2，否则返回 0。参数、文件或数据错误返回 1，错误写入标准错误。

以下内容可保存为 UTF-8 的 sample.json，与演示数据一致。

```json
{
  "a": "0.25",
  "max_width": 6,
  "calibration": [
    {"id":"C1","actual":104,"prediction":100,"scale":2},
    {"id":"C2","actual":92,"prediction":93,"scale":1},
    {"id":"C3","actual":112,"prediction":103,"scale":3}
  ],
  "forecasts": [
    {"id":"F1","prediction":105,"scale":1},
    {"id":"F2","prediction":108,"scale":2}
  ]
}
```

示例秩为 3，选中分数为 3。F1 区间为 [102,108]，全宽等于上限。F2 区间为 [102,114]，全宽 12 超限。严格模式返回 2。

## JSON 输入

根对象仅允许下表字段，行对象仅允许列出的字段。拒绝重复键。

|字段|类型与限制|
|---|---|
|a|必填数值，0 < a < 1|
|max_width|可选非负数值，与预测同单位，省略时不比较宽度|
|calibration|必填非空数组，每行必填 id、actual、prediction、scale|
|forecasts|必填非空数组，每行必填 id、prediction、scale|

id 为两组全局唯一的非空字符串，区分大小写，禁止首尾空白、控制字符、格式字符、代理码点、行与段分隔符。
actual 和 prediction 可为负，scale 必须为正。数值可用 JSON 数字或普通十进制字符串，整数部分必填，可带负号和小数部分，两部分各限 36 位 ASCII 数字。拒绝布尔值、指数、非有限值和空白。

## 规则与边界

按 |actual − prediction| / scale 升序排列，重复分数分别计数。将 a 化为整数比，精确计算从 1 起的秩 k = ceil((n+1)(1−a))。
分数排序和全宽比较均使用十进制交叉乘积。有限时半宽为第 k 个分数乘新尺度，下界和上界分别为点预测减、加半宽。

|条件|处理|
|---|---|
|k < n 或 k = n|取对应分数，等于 n 时取最大值|
|k > n|全体无界，产生一条 CRITICAL / UNBOUNDED|
|全宽小于或等于上限|excessive 为 false|
|全宽大于上限|excessive 为 true，每行产生一条 CRITICAL / EXCESSIVE_WIDTH|

## JSON 输出

根对象含以下字段。十进制量以普通字符串输出，最多保留 72 位小数，ROUND_HALF_UP，去尾零，负零归零。各值独立舍入，显示结果可能掩盖微小差异，判定使用舍入前的值。

|字段|含义|
|---|---|
|skill_id、policy、disclaimer|技能目录名、拟议参数标记、辅助用途声明，均为字符串|
|a、max_width|输入参数，未设置上限时 max_width 为 null|
|n、rank|校准条数和秩，均为整数|
|unbounded、score|无界布尔值、选中分数，无界时 score 为 null|
|intervals|按输入顺序的对象数组，每项含 id、prediction、scale、lower、upper、width、excessive|
|alerts|告警对象数组，无告警时为空。每项含 level（CRITICAL）、code、id、message（中文说明），全体无界时 id 为 null|

lower、upper、width 为下界、上界、全宽，无界时均为 null。excessive 为布尔值，无界或未设置上限时为 null。

## 资源索引

- `engine.py` 提供校准计算、JSON 和中文 Markdown 报告。
- `test_engine.py` 提供边界、输入校验和命令行回归测试。
