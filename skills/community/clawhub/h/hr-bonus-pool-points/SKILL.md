---
name: hr-bonus-pool-points
display_name: "奖金积分封顶再分配核算"
version: "1.0.0"
description: "Allocate a bonus pool by points, enforce individual caps and reconcile residual cents."
description_zh: "按积分反复分配封顶后的余额，逐人核对奖金、尾分与结余。"
---
# 奖金积分封顶再分配核算

适用于奖金试算、封顶复核和尾分核对。个人上限及全额分配规则均为**拟议 / PENDING_POLICY_PARAM**。
仅供辅助核算，不构成最终审计结论或发放授权。请使用脱敏 ID。工具不核验积分来源、制度审批及税务处理。

## 使用示例

在技能目录下使用 Python 3.10+，将以下内容保存为 input.json。

```json
{
  "pool": "100.01",
  "employees": [
    {"id": "A", "points": 6, "cap": "40"},
    {"id": "B", "points": 2, "cap": "50"},
    {"id": "C", "points": 2, "cap": "50"}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件中 A 封顶后剩余 60.01 元，B 与 C 余数相同，B 优先补一分。
A、B、C 分别获 40.00、30.01、30.00 元，结余 0.00 元，退出 0。
内置演示要求全额分配，6000.01 元中有 0.01 元无法分配，普通模式退出 0，严格模式退出 2。

## 接口

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 仅遇 CRITICAL 返回 2，否则成功返回 0。参数或输入错误始终返回 1，错误写入标准错误流。

输入为 UTF-8 JSON 对象，可带 BOM。禁止重复键和额外字段。

|字段|类型及约束|
|---|---|
|pool|必填，非负奖金池，元，须为整分|
|employees|必填，非空对象数组|
|employees[].id|必填，唯一非空可打印字符串，无首尾空格，区分大小写|
|employees[].points|必填，非负积分，可含小数|
|employees[].cap|必填，非负个人上限，元，须为整分|
|require_full_allocation|可选布尔值，默认 false，拟议 / PENDING_POLICY_PARAM|

数值可用 JSON 数字或十进制字符串，最长 128 字符（技术限制）。字符串仅允许可选负号、ASCII 数字及可选的小数点和小数位。
负零按零处理，允许多余尾零。拒绝科学记数法、非有限数和布尔数值。

## 核算与边界

|条件|处理|
|---|---|
|积分或上限为零|保留明细，奖金为零|
|奖金池为零|全员零奖金，无预警|
|当轮剩余池 × 个人积分 ≥ 个人上限 × 活跃总积分|本轮所有达到或超过上限者同时按上限固定，扣除后重新计算|
|所有活跃份额均低于上限|按比例向下取整到分，余数降序、同余按 ID Unicode 码点升序，每人最多补一分|
|活跃积分耗尽仍有结余|UNSPENT_POOL，默认 WARNING，要求全额时 CRITICAL|

全程使用 Decimal。分配时以整分取商和余数，金额展示使用 ROUND_HALF_UP。
已分配加结余等于奖金池，零积分人员不参与补分。

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议标记和辅助核算声明字符串。
- `require_full_allocation` 为实际使用的布尔值。
- `pool`、`allocated`、`unspent` 为奖金池、已分配和结余。
- `employees` 按 ID 升序，每项含 `id`、去尾零的积分字符串 `points`、上限 `cap` 和奖金 `award`。所有输出金额均为两位小数的元字符串。
- `alerts` 为提示数组，每项含字符串 `level`、`code`、`message`，无提示时为空数组。

## 资源索引

- `engine.py` 提供命令行、计算和中文报告。
- `test_engine.py` 验证分配边界、输入校验及退出码。
