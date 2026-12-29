---
name: tracer-activity-decay
display_name: "示踪剂衰变交接活度复核"
version: "1.0.0"
description: "Compare receipt readings with decay estimates using an absolute tolerance."
description_zh: "按经过小时和半衰期估算交接活度，标记非正半衰期及绝对偏差超限记录。"
---
# 示踪剂衰变交接活度复核

用于核对交接记录。仅作辅助工具，须人工复核，不构成最终审核或放行依据。
仅使用输入数据，不推定核素、半衰期或验收标准，不做单位换算或仪器校准。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 input.json 即可复核自备记录。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "tolerance": "2",
  "records": [
    {"id": "样本-A", "initial_activity": 100, "half_life_hours": 6, "elapsed_hours": 6, "receipt_reading": 52}
  ]
}
```

示例经过 1 个半衰期，预计活度 50，绝对偏差 2，等于容差，返回 OK，退出码 0。
演示另含超限和半衰期为零各一条。

- 必选且互斥的来源为 `--demo` 或 `--input <path.json>`（UTF-8，可带 BOM）。
- `--format json|md` 默认为 json。用 `-h` 或 `--help` 查看帮助。
- 正常生成报告返回 0。加 `--strict-exit` 时有 CRITICAL 返回 2。参数或输入错误返回 1，仅向标准错误输出诊断。

## 输入约定

所有字段必填，拒绝重复键和额外字段。根对象包含以下两项。

- `tolerance` 为非负绝对容差，全批共用，始终标注 **拟议 / PENDING_POLICY_PARAM**。
- `records` 为 1 至 1000 个对象的数组。每条包含下表五项。

|字段|含义及范围|
|---|---|
|id|批内唯一，区分大小写，1 至 64 字符。首位为 ASCII 字母、数字或汉字（一至鿿），后续还允许下划线、点和短横线|
|initial_activity|初始活度，非负|
|half_life_hours|半衰期，小时，非正值按下表标记|
|elapsed_hours|从初始时刻至交接的小时数，非负|
|receipt_reading|接收活度读数，非负|

活度、读数与容差须同单位。数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 18 位，
可带负号和 1 至 12 位小数。拒绝布尔值、空白、非有限数和科学计数法。负零归零。

## 判定与输出

半衰期数 n = 经过小时 ÷ 半衰期小时。预计活度 = 初始活度 × 2^(-n)。
绝对偏差 = |接收读数 − 预计活度|。

|条件|level|code|
|---|---|---|
|半衰期 ≤ 0|CRITICAL|NONPOSITIVE_HALF_LIFE|
|偏差 < 容差|OK|OK|
|偏差 = 容差|OK|OK|
|偏差 > 容差|CRITICAL|DEVIATION_EXCEEDED|

Decimal 工作精度为 100 位，先判定，再按 ROUND_HALF_UP 展示至多 12 位小数。
超过 200 个半衰期时预计活度按 0 展示，判定保留正尾数对零读数、零容差的影响。
展示值相同仍可能超限，复核时请查原始数据。

JSON 根对象含 `title`（标题）、`policy`（容差标记）、`disclaimer`（免责声明）、
`tolerance`（容差）、`critical_count`（严重异常条数，整数）、`records`（按原顺序）。
每条回显五项输入，并增加以下字段。

- `elapsed_half_lives`、`expected_activity`、`absolute_deviation` 分别为半衰期数、预计活度、绝对偏差。半衰期非正时三项均为 null。
- `level`、`code` 为上表字符串，`message` 为中文说明。

除计数和 null 外，标量均为字符串，十进制值去掉小数末尾的零。Markdown 以中文表格列出明细，未计算项显示为破折号。

## 资源索引

- `engine.py` — Python 3.10+ 标准库命令行入口
- `test_engine.py` — 单元测试和命令行验证
- `SKILL.md` — 使用说明与数据约定
