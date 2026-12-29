---
name: actuarial-life-table
display_name: "生命表生存年金现值核算"
version: "1.0.0"
description: "Calculate a temporary life annuity due from annual conditional mortality and flag missing ages."
description_zh: "按逐龄条件死亡率核算定期生存年金的年初给付现值，列示缺龄及复核提示。"
---
# 生命表生存年金现值核算

适用于逐龄死亡率表核对、固定年初给付测算与人工复算。仅作辅助核算，不构成最终审计或精算结论，须人工复核。
参数及未确认阈值统一标记为 **拟议 / PENDING_POLICY_PARAM**。示例为合成数据。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md，
`--strict-exit` 开启严格退出，`-h` 或 `--help` 显示帮助。
正常或仅 WARNING 返回 0，CRITICAL 默认返回 0，严格模式返回 2。
输入或参数错误返回 1，错误写入标准错误。演示在 62 岁和 64 岁缺表，严格模式返回 2。

以下内容保存为 UTF-8 的 input.json（允许 BOM）。

```json
{
  "start_age": 60,
  "term": 3,
  "annual_benefit": "1000",
  "discount_rate": "0.10",
  "mortality": [
    {"age": 60, "qx": "0.01"},
    {"age": 61, "qx": "0.02"},
    {"age": 62, "qx": "0.03"}
  ]
}
```

示例的年初生存率依次为 1、0.99、0.9702，总现值为 2701.82 元，
期末生存率为 0.941094，严格退出码为 0。

## 输入与边界

根对象和数组元素均须完整且无多余字段，禁止重复键。数值可用 JSON 数字或普通十进制字符串，
可带前导负号，整数部分 1 至 30 位，若有小数则保留 1 至 12 位，均限 ASCII 数字。
拒绝指数、空白、控制符、布尔、非有限值。负零归零，整数值允许小数尾零。

|字段|有效边界与用途|
|---|---|
|start_age|非负整岁，起算时已生存|
|term|正整数年，start_age + term ≤ 150；150 为拟议的模型适用上限|
|annual_benefit|≥ 0，固定给付，单位元|
|discount_rate|有效年利率 i > -1，0 表示不折现，0.03 表示 3%|
|mortality|数组，可为空；按 age 严格递增，表外年度也校验但不计入|
|mortality[].age|0 至 150 的整数，唯一年龄标识|
|mortality[].qx|[0,1]，已活到该年龄者随后一年内的死亡概率|

令 x 为起始年龄，n 为期限，B 为给付。S(0)=1，
S(t+1)=S(t)×(1−q[x+t])。对 t 从 0 至 n−1 累加 B×S(t)/(1+i)^t。
q 为 0 时生存率不变，为 1 时后续生存率为零。当年给付先于当年死亡事件。
使用 Decimal 通分累加，ROUND_HALF_UP 输出。总额独立舍入，与展示行之和可能存在分差。

|缺失年龄|处理|
|---|---|
|x 至 x+n−2|逐项 CRITICAL，保留可算行，后续未知值及总现值为 null|
|x+n−1|WARNING，仅使期末生存率未知|
|给付区间外|无提示|

完整性检查覆盖全部给付年度，即使给付或生存率已为零。缺龄后不插值、不续接。
不处理年末给付、变额给付、费用、选择效应或利率曲线。生命表来源和适用性由人工核验。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、参数标记、人工复核声明|
|start_age、term|整数，起始年龄和期限|
|annual_benefit、discount_rate|十进制字符串，原始给付及年利率|
|rows|按年度排列的对象数组|
|rows[].year、rows[].age|整数，从 1 开始的年度和年初年龄|
|rows[].qx|条件死亡率字符串或 null|
|rows[].survival、end_survival|年初、期末生存率，12 位小数字符串或 null|
|rows[].payment_pv、present_value|当年及合计现值，2 位小数元字符串或 null|
|alerts|提示对象数组，无提示时为空数组|
|alerts[].level、alerts[].code|字符串，WARNING 或 CRITICAL，代码 MISSING_AGE|
|alerts[].age、alerts[].message|缺失年龄整数、中文说明字符串|

## 资源索引

- `engine.py` 提供命令行、核算与报告。
- `test_engine.py` 包含边界、文档示例和 CLI 回归测试。
- `SKILL.md` 说明接口和核算口径。
