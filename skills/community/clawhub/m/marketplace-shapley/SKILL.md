---
name: marketplace-shapley
display_name: "联合促销增量收益分配"
version: "1.0.0"
description: "Allocate incremental profit by exact Shapley enumeration and reconcile rounded payouts."
description_zh: "从各合作子集的利润测算伙伴贡献，检查漏报、冲突与分配尾差。"
---
# 联合促销增量收益分配

适用于已取得同周期、同币种、同成本口径的全部组合利润，需要复盘联合促销或拟定分成时。
仅作辅助测算，须人工复核，不构成最终审计或结算依据。无法验证利润真实性或因果关系，不推算缺失利润。

## 使用示例

在仓库根目录运行，需 Python 3.10+。将下例保存为 UTF-8 文件 input.json。

```json
{
  "partners": ["A", "B"],
  "subsets": [
    {"members": [], "profit": "800"},
    {"members": ["A"], "profit": "920"},
    {"members": ["B"], "profit": 880},
    {"members": ["B", "A"], "profit": "1050.01"}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例增量为 250.01，独立舍入后 A 为 145.01、B 为 105.01。A 调减 0.01，最终分别为 145.00、105.01。

- `--input 路径` 与 `--demo` 必选其一。演示依次展示完整案例和缺少 A 单方利润的案例。
- `--format json|md` 默认 json。md 为中文报告，使用 Markdown 表格。`-h` 或 `--help` 显示帮助。
- 有效输入默认退出 0。加 `--strict-exit` 后任一案例有 CRITICAL 则退出 2（含演示），正常或仅警告退出 0。参数或输入无效时向标准错误报错并退出 1。

## 输入与边界

根对象仅含 partners、subsets。子集对象仅含 members、profit。所有字段必填，禁止重复键。
输入文件可带 UTF-8 BOM。字符串解码后不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），写成 JSON 转义也无效。

|字段或条件|规则|
|---|---|
|partners|有序 ID 数组，1 至 10 方，越界无效。ID 非空、区分大小写，仅 ASCII 字母、数字、下划线、连字符和 U+4E00 至 U+9FFF 汉字|
|subsets|子集对象数组，含空集和全集，应有 2^n 种。空数组按全部缺失处理|
|members|伙伴 ID 数组，顺序无关，空数组表示基线。未知成员或任一 ID 数组内重复均无效|
|profit|普通十进制 JSON 数或同写法字符串，允许负、零、正利润。仅用 ASCII 数字，可带负号，整数部分除 0 外无前导零。小数部分可省略，若有小数点，其后至少一位。两种形式均禁用指数、非有限值、布尔值和数值内空白|
|子集重复或缺失|同组合出现相等数值（如 0 与 "-0.00"）即为输入无效，即使另有冲突值也如此。否则同组合多个异值报 PROFIT_CONFLICT，缺失报 MISSING_SUBSET，每个问题组合列一条 CRITICAL|

利润计算按输入位数和小数位数设置局部精度，指数范围使用 Python `decimal` 的 `MIN_EMIN` 至 `MAX_EMAX`。
普通十进制写法的 1 后接 1,000,000 个零可精确分配。实际规模受 `decimal` 实现的精度与指数范围、可用内存及输出容量限制。

## 算法与输出

对每个大小为 k 的子集 S 和每个未加入的伙伴 i，计算 v(S∪{i})−v(S)，
权重为 k! × (n−k−1)! / n!。按伙伴累加加权分子，以共同分母核对总和等于全集减空集。
独立舍入值、尾差调整、最终分配、目标、分配合计和差额按 ROUND_HALF_UP 保留两位，负零归零。
基线、全集、精确增量和边际增益不舍入，去除小数末尾多余的零。

尾差处理为**拟议 / PENDING_POLICY_PARAM**。增量舍入值减独立舍入合计若为正，按精确份额减舍入值从大到小各加一分；
为负则从小到大各减一分。平局按 partners 顺序，零差不调整。无额外业务阈值。

JSON 根对象含 title（标题）、policy（拟议规则）、disclaimer（复核声明）三个字符串及 reports（案例数组，文件输入一项）。各案例字段如下。

|字段|类型及含义|
|---|---|
|partners、expected、received|原伙伴数组、应有组合数、实收不同组合数，计数为整数|
|alerts|数组，每项为 level（CRITICAL）、code（上述错误码）、members（相关 ID 数组）|
|marginals|数组，每项为 partner（加入 ID）、members（原子集）、gain（增益）、numerator、denominator（权重分子、分母）|
|allocations|数组，每项为 partner、rounded（独立舍入）、adjustment（带符号调整）、amount（最终金额）|
|reconciliation|对象，含 empty、grand、incremental（基线、全集、精确增量）、target（舍入目标）、adjustment（总调整）、allocated（分配合计）、difference（目标减合计）|

金额及权重分子分母均为十进制字符串。严重问题使该案例的 marginals 和 allocations 为空数组，reconciliation 为 null。

Markdown 案例标题、问题列表、分配表和边际收益表中的每个伙伴 ID 均使用行内代码，多个 ID 以顿号分隔。
例如 `__B__` 和 `B` 显示为两个不同的 ID。空集标为“空集 ∅”，仅含名为“空集”的伙伴时显示为 `空集`。
问题案例显示组合计数、问题列表和暂停分配提示，省略分配与边际收益表。

## 资源索引

- `engine.py` 负责离线校验、枚举、对账和报告。
- `test_engine.py` 包含标准库单元测试和命令行验证。
