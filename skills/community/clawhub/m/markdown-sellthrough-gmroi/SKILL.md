---
name: markdown-sellthrough-gmroi
display_name: "零售清仓折扣与库存回报"
version: "1.0.0"
description: "Replay offline markdown paths and rank eligible plans by total contribution."
description_zh: "计算历史售罄率与库存毛利回报，逐期匹配需求并比较达标清仓方案。"
---
# 零售清仓折扣与库存回报

适用于单品、固定单位成本、无补货和退货的季末清仓。所有规则、目标和预警阈值均为拟议 / PENDING_POLICY_PARAM。
仅为离线辅助工具，结果须经专业复核，不构成最终审计结论。

## 使用示例

在技能目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `case.json`（可带 BOM）。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format` 可选 json 或 md，默认 md。
`--strict-exit` 下任一路径 CRITICAL 返回 2（演示包含此情况），正常或仅 WARNING 返回 0。
省略该开关时有效报告返回 0。输入或参数无效返回 1，错误写入标准错误。`-h` 或 `--help` 查看帮助。

```json
{
  "opening_units": 20, "sold_units": 10, "sales_revenue": "900.00",
  "unit_cost": 60, "list_price": 100,
  "liquidation_price": 35, "liquidation_fee": 5, "target_pct": 80,
  "periods": [
    {"period": 1, "offers": [{"markdown_pct": 10, "demand": 3}]},
    {"period": 2, "offers": [{"markdown_pct": 20, "demand": 5},
                             {"markdown_pct": 50, "demand": 9}]}
  ],
  "paths": [
    {"id": "A", "markdowns_pct": [10, 20]},
    {"id": "B", "markdowns_pct": [10, 50]}
  ]
}
```

示例历史售罄率 50.0000%，平均库存成本 900.000，GMROI 为 0.3333 倍。
A 售出 8 件，毛利 190.00，尾货净贡献 -60.00，总贡献 130.00。
B 售出 10 件，总贡献 20.00。排名为 A、B，无预警，严格模式返回 0。

## JSON 输入

各层字段均必填且不得重复或添加。数组均非空。数值可用 JSON 数字或十进制字符串，
仅允许可选负号、ASCII 数字及可选小数部分，最长 64 字符，禁止科学计数、布尔值和非有限数。
负零归零。非负数上限为 10 的 15 次方，百分数另限 0 至 100（含端点）。
件数、期次为整数，金额单位元，最多两位小数，百分数最多四位小数，末尾多余零允许。

|字段|含义与约束|
|---|---|
|opening_units, sold_units|历史期初件数大于零，历史销量小于期初件数|
|sales_revenue|历史销售收入，销量为零时须为零|
|unit_cost, list_price|单位成本和清仓前标价，均大于零|
|liquidation_price, liquidation_fee|每件尾货回收价和处置费，允许费高于价|
|target_pct|拟议最低清仓率，PENDING_POLICY_PARAM|
|periods[]|每项含从 1 连续递增的 period 和需求表 offers[]|
|offers[]|每项含当期唯一降价率 markdown_pct 和需求件数 demand|
|paths[]|每项含唯一字符串 id 和逐期降价率数组 markdowns_pct|
|id|区分大小写，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|markdowns_pct|每期一个值，非递减且必须在当期表内，售完后仍校验|

## 规则与边界

使用 Decimal 和 ROUND_HALF_UP。历史剩余 = 期初 − 历史销量，历史售罄率 = 历史销量 / 期初 × 100%。
历史毛利 = 收入 − 历史销量 × 单位成本，平均库存成本 = (期初 + 历史剩余) × 单位成本 / 2。
GMROI = 历史毛利 / 平均库存成本，按历史期间计算，不年化。

每条路径从相同的历史剩余开始。降价率 20 表示按原标价的 80% 出售，各期独立按原标价计算，单价先舍入到分。
每期销量取需求与期初可售量的较小值，未满足需求不结转。清仓毛利累计各期销量 × (单价 − 单位成本)。
尾货净贡献 = 末期剩余 × (回收价 − 处置费 − 单位成本)。总贡献 = 清仓毛利 + 尾货净贡献。
清仓率 = 路径销量 / 历史剩余 × 100%，尾货处置不计销量。按未舍入值判定。

|拟议判定 PENDING_POLICY_PARAM|小于|等于|大于|
|---|---|---|---|
|清仓率与目标|CRITICAL / TARGET_MISSED，排除|入围|入围|
|总贡献与零|WARNING / NEGATIVE_TOTAL|无此预警|无此预警|
|需求与可售量|按需求出售|售罄|售罄，截断超量|

入围路径按总贡献降序，同额按 id 的 Unicode 码点顺序升序。无入围时排名为空。
只回放用户提供的需求，未估算需求弹性、税费、持有成本或时间价值。

## JSON 输出

所有数值为定点字符串，整数无小数，金额两位（平均库存成本三位），百分数及 GMROI 四位。

- 顶层 title、policy、disclaimer 为标题、规则标记、辅助声明字符串，target_pct 为目标。
- history 含 sell_through_pct、remaining、gross_profit、average_inventory_cost、gmroi，依次为历史售罄率、剩余件数、毛利、平均库存成本、库存毛利回报倍数。
- paths[] 按输入顺序含 id、steps[]、sold、remaining、clearance_pct、eligible、gross_profit、liquidation_contribution、total_contribution，分别为路径标识、明细、累计销量、剩余、清仓率、达标布尔值、清仓毛利、尾货净贡献、总贡献。
- steps[] 含 period、markdown_pct、price、demand、sold、remaining、gross_profit，分别为期次、降价率、成交单价、需求、销量、期末剩余、当期毛利。
- ranking 为入围 id 字符串数组。alerts[] 每项含字符串 id、level、code，等级和代码见边界表，无预警为空数组。

## 资源索引

- `engine.py` 提供离线 CLI、内置演示和中文报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
- `SKILL.md` 提供字段、公式与可运行示例。
