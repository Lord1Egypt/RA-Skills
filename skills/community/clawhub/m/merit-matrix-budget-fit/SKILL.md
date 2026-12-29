---
name: merit-matrix-budget-fit
display_name: "调薪矩阵与预算系数反算"
version: "1.0.0"
description: "Find the highest affordable integer multiplier in basis points after rounding each employee's raise to cents."
description_zh: "按职级和评级匹配调薪比例，反算预算内最高整数基点系数，核对结余、下一步超支或下限缺口。"
---
# 调薪矩阵与预算系数反算

用于统一调薪系数测算和逐人复核。矩阵、预算及系数上下限均为拟议 / PENDING_POLICY_PARAM。
仅作预算测算辅助工具，不构成最终审计结论或调薪审批。只使用脱敏标识，薪资和预算须同币种、同周期，不含税费或其他联动成本。

## 使用示例

在技能目录运行，Python 3.10+，仅依赖标准库。将下例保存为 `input.json`。

```json
{
  "employees": [
    {"id":"E01","salary":"8000.00","grade":"G1","rating":"B"},
    {"id":"E02","salary":12000,"grade":"G2","rating":"A"}
  ],
  "grid": {
    "G1":{"A":"0.05","B":"0.03"},
    "G2":{"A":"0.06","B":"0.04"}
  },
  "budget":"960.05",
  "min_bp":9000,
  "max_bp":11000
}
```

```shell
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例在 10000 基点分别增加 240.00、720.00 元，结余 0.05 元。10001 基点合计 960.09 元，超支 0.04 元。
内置演示将预算降至 800.00 元，下限缺口 64.00 元。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0。启用 `--strict-exit` 时 CRITICAL 退出 2，其余退出 0。
输入或参数错误退出 1，错误写入标准错误流。`-h` 或 `--help` 查看帮助。

## 输入约定

UTF-8 JSON 对象，允许 BOM。示例所列字段全部必填，拒绝多余字段及重复键。

|字段|类型及约束|
|---|---|
|employees|非空对象数组，按原顺序输出|
|employees[].id|唯一员工标识|
|employees[].grade、employees[].rating|职级和评级，须精确匹配矩阵|
|employees[].salary、budget|非负金额，单位元，最多两位小数|
|grid|非空职级对象，每行是评级到非负比例的非空对象，所有行评级集合相同。比例最多 12 位小数，0.05 表示 5%|
|min_bp、max_bp|非负整数基点，允许整数值小数，下限不得超过上限，10000 表示原比例|

标识及矩阵键均为区分大小写的非空字符串，禁止首尾空白、C0、DEL、C1、行和段分隔符及孤立代理码位。
数值接受 JSON 数字或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串，整数部分有效位最多 30 位。
金额和比例按输入的小数位数校验，末尾的零也计入位数，正零和负零均适用。校验通过后，负零统一为零。
例如，金额 `-0.00` 合法，`0.000`、`"-0.000"` 和 `"1.000"` 均不合法。基点只要求数值为整数，例如 `"10000.000"` 合法。
拒绝布尔、非有限数及科学计数法（包括 JSON 数字和字符串形式）。

## 计算与边界

逐人计算 `salary × rate × m / 10000`，以 Decimal 和 ROUND_HALF_UP 舍入到分后求和。
总额随整数 m 单调不减，闭区间二分查找可行的最右点。

|条件|处理|
|---|---|
|总额 < 预算|可行，继续向上查找|
|总额 = 预算|可行，继续检查同额区间|
|总额 > 预算|缩小上界，下限也超支则 CRITICAL / NO_FIT|
|上限可行或全部费率为零|取上限，无下一步|
|缺失单元、负费率、重复员工或逆序区间|输入错误，停止测算|

## JSON 输出

|字段|内容|
|---|---|
|policy、disclaimer|拟议标记与辅助工具声明，字符串|
|budget、min_bp、max_bp|预算金额和整数范围|
|best_bp|最高可行整数基点，无解为 null|
|trial_bp、total_raise|明细采用的整数基点和增加额合计，无解时展示下限试算|
|slack、shortfall|有解时结余、无解时下限缺口，不适用项为 null|
|next_bp、next_overrun|最优值加一及其超预算金额，无解或已达上限时均为 null|
|employees|数组，每项含 id、grade、rating、salary、rate（普通十进制比例字符串）、raise_amount（个人增加额）|
|alerts|有解为空数组，无解含一个对象，level 为 CRITICAL，code 为 NO_FIT，message 为中文说明|

所有输出金额均为固定两位小数字符串。Markdown 展示同一试算结果。

## 资源索引

- `engine.py` 命令行入口、输入校验与反算。
- `test_engine.py` 边界、异常及命令行回归测试。
