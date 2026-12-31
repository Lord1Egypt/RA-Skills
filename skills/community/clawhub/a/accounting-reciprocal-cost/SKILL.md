---
name: accounting-reciprocal-cost
display_name: "辅助部门交互分配成本核算"
version: "1.0.0"
description: "Solve reciprocal service costs and reconcile operating unit allocations."
description_zh: "按辅助部门相互服务比例联立求解总成本，核对经营部门分摊及申报差异。"
---
# 辅助部门交互分配成本核算

适用于同一期间、同一币种的辅助部门交互服务和经营部门成本归集。仅供辅助核算，不构成最终审计结论。
不核验原始凭证、比例依据或期间归属。政策参数统一标记为拟议 / PENDING_POLICY_PARAM，无默认容差。

## 使用示例

在仓库根目录运行。将下方输入保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "services": [
    {"id":"动力","cost":800,"shares":{"维修":"0.2","甲线":"0.8"}},
    {"id":"维修","cost":"300","shares":{"动力":0.4,"乙线":0.6}}
  ],
  "operating_units":["甲线","乙线"],
  "declared_total":1100
}
```

动力总成本 1000.00 元，维修总成本 500.00 元。甲线分摊 800.00 元，乙线分摊 300.00 元，尾差 0.00 元，无预警。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
有效报告默认退出 0。加 `--strict-exit` 后有 CRITICAL 退出 2，其他有效报告仍退出 0。
演示内置申报冲突。输入、参数或求解无效时向标准错误输出诊断并退出 1。

## 输入约定

根对象及部门记录不接受额外字段，所有对象禁止重复键。

|字段|类型与含义|
|---|---|
|services|必填数组，1 至 64 个辅助部门|
|services[].id|必填部门 ID|
|services[].cost|必填原始成本，元，不含交互转入|
|services[].shares|必填对象，接收部门 ID 映射至比例，允许自用，遗漏按零，禁止未知 ID|
|operating_units|必填数组，1 至 1000 个经营部门 ID|
|declared_total|可选申报原始成本总额，元|

ID 为全局唯一、区分大小写的非空字符串，禁止首尾空白、控制字符、行段分隔符及孤立代理码。
数值可为 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，小数部分如有则 1 至 18 位，使用 ASCII 数字。
不接受指数、正号、布尔值、非有限数和负数，负零按零。比例用 0 到 1 的小数。

## 规则与边界

按 services 顺序建立提供方为行、辅助接收方为列的比例矩阵 S。以原始成本 c 求解 (I − Sᵀ)t = c。
采用 Decimal 放大为整数、列内选绝对值最大主元的无分数消元，以公共分母回代。
各经营部门分摊为各辅助总成本乘对应比例后求和。舍入前严格核对分摊合计与原始合计。

|条件|处理|
|---|---|
|行和小于或大于 1|拒绝，不重标比例|
|行和等于 1|继续，若主元为零则拒绝奇异系统，即使原始成本为零|
|申报低于或高于原始合计|按舍入前数值触发 CRITICAL / TOTAL_CONFLICT|
|申报相等或省略|无申报冲突|
|尾差小于或大于零|WARNING / ROUNDING_GAP，不自动调账|
|尾差为零|无尾差预警|

## JSON 输出

金额均为 ROUND_HALF_UP 保留两位的元数字符串。显示金额相同仍可能存在分以下的申报冲突。

|字段|含义|
|---|---|
|title / policy / disclaimer|标题、拟议参数标记、辅助核算声明，均为字符串|
|service_totals|辅助 ID 到交互总成本的对象，含内部转入，不能直接相加作原始合计|
|allocations|经营 ID 到分摊金额的对象|
|original_total / allocated_total|原始成本先合计后舍入 / 经营分摊先逐部门舍入后合计|
|declared_total|申报金额，未提供为 null|
|rounding_gap|allocated_total 减 original_total|
|alerts|数组，每项含字符串 level、code、message，等级及代码见边界表，无提示为空数组|

## 资源索引

- `engine.py` 提供命令行、求解及报告。
- `test_engine.py` 覆盖计算、输入、示例和退出码。
