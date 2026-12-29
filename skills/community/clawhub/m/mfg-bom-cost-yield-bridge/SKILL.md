---
name: mfg-bom-cost-yield-bridge
display_name: "制造业多级 BOM 成本滚算、报废良率损耗与标准成本-实际成本差异桥审计器"
version: "1.0.0"
description: "Roll up manufacturing BOMs and reconcile five cost variances against batch actuals."
description_zh: "核算多级制造成本，检查循环、单一来源、价损漂移与差异桥断裂。"
---
# 制造成本复核

适用于离散或流程制造单批次标准成本复核。仅作成本复核辅助工具，不构成最终审计结论。

## 使用示例

在本目录运行，第三条读取下方 UTF-8 JSON 保存的 input.json。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。可选 `--format json|md` 默认 md。
输入或参数错误返回 1，错误写入 stderr。有效报告默认返回 0，添加 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。
演示标准 290，实际 365，桥合计 69，差额 6。下例标准 24，实际 26，材料价格差异 2，差额 0，无预警。

```json
{
  "root":"FG","output":2,"actual_total":26,
  "policy":{"price_limit":"0.1","scrap_limit":"0.02"},
  "nodes":[
    {"id":"FG","hours":1,"rate":1,"actual_hours":2,"actual_rate":1,
     "machine_hours":1,"overhead_rate":1,
     "children":[{"id":"R","qty":"0.9","scrap":"0.1","actual_scrap":"0.1"}]},
    {"id":"R","price":10,"actual_price":11,"actual_qty":2,"sources":2}
  ]
}
```

## 输入约定

以下字段除 policy 及其子字段可省略外均必填。拒绝重复键、未知字段、空数组和布尔数。
金额用元，时间用小时，比例 0.1 表示 10%。数值可用 JSON 数或十进制字符串，整数部分最多 12 位、小数最多 6 位，非负，允许负零，禁用指数。
标识为区分大小写的 ASCII 字母开头，后接至多 31 个 ASCII 字母、数字、下划线或短横线。

- root 为根标识，output 为正合格产量，actual_total 为独立提供的整批实际制造总成本。
- nodes 为 1 至 128 个唯一 id 节点。所有节点须从根可达。共用节点只登记一次实际数。
- 外购叶节点含 id、标准单价 price、实际单价 actual_price、整批实际耗用 actual_qty、正整数来源数 sources。
- 自制节点含 id、单位标准人工 hours、标准时薪 rate、整批实际人工 actual_hours、实际时薪 actual_rate、单位标准机时 machine_hours、机时制造费用率 overhead_rate，以及 children 数组。
- 每条 children 边含子件 id、每单位父项正净用量 qty、标准报废率 scrap 和实测报废率 actual_scrap。子件须存在且同父下唯一，两种报废率均在 [0,1)。
- policy 阈值均为拟议 / PENDING_POLICY_PARAM。price_limit 为相对价差上限，默认 0.05，scrap_limit 为报废率绝对变化上限，默认 0.02，最大 1。

## 规则与边界

两套毛量分别按 qty / (1 − 对应报废率) 用 Decimal ROUND_HALF_UP 定至 12 位小数。
由根产量沿边乘毛量并汇总各路径，得到标准量与按实测损耗调整量。反向按标准毛量累加子件单位材料、人工和制造费用，另加本级工时乘费率。金额不再舍入。

|条件|处理|
|---|---|
|任意循环，含自环|CRITICAL BOM_CYCLE，停止计算|
|外购件绝对单价差 > price_limit × 标准单价|WARNING PRICE_DRIFT，标准价零时任何上涨触发|
|边报废率绝对变化 > scrap_limit|WARNING SCRAP_DRIFT|
|上述偏差小于或等于界限|无对应漂移提示|
|sources = 1|WARNING SINGLE_SOURCE|
|总差异与五项和不相等|CRITICAL BRIDGE_BREAK，无容差|

五项分别按节点求和，正值为超支。为避免重复计损，SQ 为调整量，SH 为调整量乘本级标准工时。

- material_price 为 (实际单价 − 标准单价) × 实际耗用。
- material_usage 为 (实际耗用 − SQ) × 标准单价。
- labor_rate 为 (实际时薪 − 标准时薪) × 实际人工小时。
- labor_efficiency 为 (实际人工小时 − SH) × 标准时薪。
- yield_scrap 为 (调整量 − 标准量) × 本级自增标准成本，叶件取标准价，自制取本级人工及机时费用。

制造费用按调整量吸收。独立机时或费率差异、未登记成本等会留在差额中，须人工核查。
不做跨期、单位换算、联副产品分摊或来源真实性核验。

## 输出

JSON 数值均为普通十进制字符串，零统一为 "0"。Markdown 展示对应中文表格。

- 固定字段 title、disclaimer、policy（status、price_limit、scrap_limit）、root、output、actual_total、alerts（数组，每项 level、code、item，定位节点、边或循环路径）。循环时仅输出以上字段。
- rollup 按子件在前排列，每项 id、standard_qty 标准量、adjusted_qty 调整量、material 单位材料、labor 单位人工、overhead 单位制造费用、unit_cost 单位合计。
- edges 每项 parent、child、gross 标准毛量、adjusted_gross 调整毛量、scrap_delta 实测减标准报废率。
- pareto 每项 id、cost 标准批次材料成本、price_delta 实际减标准单价、cumulative_share 累计材料成本占比（半入至 12 位，材料合计为零时 null）。按成本降序，同额按 id 升序。
- standard_total 为根单位成本乘产量，adjusted_overhead 为调整后全批吸收制造费用。bridge 含上文五个同名差异字段，bridge_sum 为其和，total_variance 为实际减标准总成本，gap 为总差异减桥合计。

## 资源索引

- `engine.py` 命令行入口及脱敏演示
- `test_engine.py` 标准库回归测试，在本目录运行 `python -X utf8 -m unittest discover`
