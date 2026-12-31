---
name: parcel-girth-surcharge
display_name: "快递围长附加费互斥核算"
version: "1.0.0"
description: "Round parcel sides up, select the highest surcharge per group and reconcile one invoice."
description_zh: "逐边进位，核对围长和长边闭区间，按互斥组择高后比对单件附加费。"
---
# 快递围长附加费互斥核算

适用于单件量方复核、附加费试算和账单差异排查。步长、区间、分组和费额均为**拟议 / PENDING_POLICY_PARAM**，须另行确认。仅作辅助核算，不构成最终审计结论。工具不验证承运条款，不含基础运费、税费或多件分摊。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 作为 UTF-8 文件 `parcel.json` 提供。

```json
{
  "sides": [19.2, "99.1", 30],
  "step": 1,
  "invoice": "23.00",
  "bands": [
    {"id":"G","group":"size","metric":"girth","min":200,"max":240,"fee":20},
    {"id":"L","group":"size","metric":"longest","min":90,"max":100,"fee":12},
    {"id":"A","group":"extra","metric":"longest","min":100,"max":120,"fee":3}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input parcel.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

文件示例进位后三边为 100、30、20，围长 200。G 和 A 计收，L 免收，应收 23.00 元，差额 0.00 元，退出 0。内置演示另含未命中档 B，账单 35.00 元，差额 12.00 元，严格模式退出 2。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`--strict-exit` 使 CRITICAL 返回 2，正常或仅警告返回 0。未开启时有效输入均返回 0。参数或输入错误返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。

## 输入 JSON

对象字段均必填，禁止额外或重复键。数值接受普通 JSON 数字或十进制字符串，整数部分 1 至 30 位，小数部分可省略或为 1 至 12 位，限 ASCII 数字。拒绝负值、指数、布尔值、非有限值、空白或加号。负零归零。

|字段|约束|
|---|---|
|sides|恰好三个正数，单位厘米，任意顺序|
|step|正数，量方步长，厘米|
|invoice|非负数，单件附加费账单总额，元|
|bands|1 至 10000 个档位对象，顺序任意|
|bands[].id|全局唯一档位标识|
|bands[].group|互斥组标识，重复表示同组|
|bands[].metric|girth 为围长，longest 为长边|
|bands[].min、max|非负下界及上界，厘米，必须同时给出|
|bands[].fee|非负固定收费，元|

id、group 区分大小写，限 1 至 64 个英文字母、ASCII 数字、汉字（U+4E00 至 U+9FFF）、下划线或短横线。所有字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义后解码出的控制字符。

## 规则与边界

每边独立向上取至步长的整数倍，再按降序排列为 L、W、H。长边为 L，围长为 L + 2 × (W + H)。全程 Decimal 运算。

|条件|处理|
|---|---|
|边长恰为步长倍数 / 略超|保持 / 进到下一倍数|
|下界大于上界 / 两者相等|拒绝 / 仅命中该点|
|同组同指标区间重叠或共用端点|即使本件未命中也拒绝|
|指标小于下界或大于上界|未命中，空档不收费|
|指标等于任一端点或在区间内|命中|
|同组不同指标同时命中|原费额最高者计收，并列取 id 按 Unicode 顺序最小者|
|不同组命中|各组计收费额精确相加，无命中为零|
|账单与应收分别按 ROUND_HALF_UP 保留两位后相等|无告警|
|账单高于或低于应收|均报 CRITICAL，正差表示多收，负差表示少收|

## 输出 JSON

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，技能名、拟议标记、辅助核算声明|
|sides、rounded_sides|十进制字符串数组，原顺序三边和进位后降序三边|
|step、longest、girth|十进制字符串，步长、进位后长边及围长|
|bands|按输入顺序返回 id、group、metric、min、max、fee，均为字符串，另含布尔值 matched（命中）、selected（计收）|
|expected、invoice、difference|两位小数字符串，应收、账单、账单减应收，单位元|
|alerts|空数组或含一条对象，level 为 CRITICAL，code 为 INVOICE_MISMATCH，message 为账单高于应收或账单低于应收|

量方数据和原始档位费额去除末尾多余小数零。Markdown 以量方、互斥核算、对账三节呈现结果。表格中的 id 和 group 使用行内代码，保留下划线等原始字符。JSON 原样返回这两个标识。

## 资源索引

- `engine.py` 提供命令行、演示和核算逻辑。
- `test_engine.py` 提供边界、文档示例和命令行回归测试，在当前进程内调用 `main()`，不启动子进程。
