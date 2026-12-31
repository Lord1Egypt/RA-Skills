---
name: realty-absorption-vacancy
display_name: "物业净吸纳与空置变动核算"
version: "1.0.0"
description: "Reconcile single-period stock, occupied area, net absorption and vacancy by property."
description_zh: "按物业核算单期存量、净吸纳与空置变动，核对上报期末空置面积。"
---
# 物业净吸纳与空置变动核算

用于物业台账期末结转、空置变动复核。仅供辅助核算，不构成最终审计结论。
未确认限值均为拟议 / PENDING_POLICY_PARAM。未设置空置率红线。

## 使用示例

在技能目录运行 Python 3.10+。将以下内容保存为 UTF-8 文件 `input.json`（可带 BOM）。

```json
{
  "properties": [
    {
      "id": "单元甲",
      "opening_stock": 10000,
      "opening_occupied": 8000,
      "deliveries": 1200,
      "delivered_occupied": 700,
      "withdrawals": 200,
      "withdrawn_occupied": 100,
      "move_ins": "600.00",
      "move_outs": 300,
      "reported_closing_vacancy": 2100
    }
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例文件期末存量 11000，占用 8900，空置 2100，净吸纳 900，空置增加 100，空置率 19.09%，差额 0。
演示含正常、上报冲突和零存量三项。以上命令分别退出 0、0、2。

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`--strict-exit` 使含 CRITICAL 的报告返回 2，其余有效报告返回 0。无效参数或输入返回 1，错误写入标准错误，无部分报告。`-h` 或 `--help` 查看帮助。

## 输入

根对象仅含非空数组 `properties`，每项代表同一期间的一处独立物业。拒绝重复键及未知字段。
除最后一项外均必填。面积统一用平方米，接受非负 JSON 数字或十进制字符串，允许负零并归零。
用 ASCII 数字，整数 1 至 30 位，可带小数点及 1 至 12 位小数。拒绝空白、正号、指数、非有限值、布尔值。

|字段|含义|
|---|---|
|id|唯一字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00–U+9FFF 汉字|
|opening_stock / opening_occupied|期初总存量 / 其中占用|
|deliveries / delivered_occupied|交付总量 / 其中占用|
|withdrawals / withdrawn_occupied|撤出总量 / 其中占用|
|move_ins / move_outs|迁入 / 迁出面积，排除已计入交付和撤出的占用变动|
|reported_closing_vacancy|可选，上报期末空置面积，仅用于独立对账|

## 规则与输出

JSON 根对象含 `skill_id`（同 name）、`policy`（拟议 / PENDING_POLICY_PARAM）、`disclaimer`（辅助声明）、`results`（按输入顺序）、`alerts`（无提示时为空数组）。
每个结果含原始 `id` 及下表字段。数值输出为普通十进制字符串，省去小数末尾零。面积计算不舍入。

|结果字段|算法|
|---|---|
|opening_vacancy|期初存量减期初占用|
|net_supply|交付减撤出|
|net_absorption|交付占用减撤出占用，加迁入减迁出，等于期末占用减期初占用|
|closing_stock / closing_occupied|期初存量加净供应 / 期初占用加净吸纳|
|closing_vacancy|期末存量减期末占用|
|vacancy_change / supply_less_absorption|期末空置减期初空置 / 净供应减净吸纳，两者必须相等|
|closing_vacancy_pct|期末空置除以正的期末存量乘 100，ROUND_HALF_UP 至百分数小数两位，零存量返回 null|
|reported_closing_vacancy / report_gap|上报值 / 上报减核算，未上报时均为 null|

每条提示含 `id`、`level`、`code`、`message`（中文说明）。Markdown 展示余额表和核对提示。

|边界|处理|
|---|---|
|任一占用分量超过对应总量，或撤出占用、空置分别超过期初加交付后的对应余额|输入无效，等于余额允许|
|迁出超过撤出后占用，或迁入超过撤出后空置加迁出|输入无效，等于余额允许|
|净供应、净吸纳或空置变动小于、等于或大于零|均允许|
|期末存量等于零|WARNING / ZERO_STOCK|
|上报差额小于或大于零|CRITICAL / VACANCY_CONFLICT，等于零无冲突|

按交付、撤出、迁出、迁入顺序结转。单期汇总无法还原逐笔时序，同一面积多次周转可能超出上述余额，需先分期。工具不核验台账真实性。

## 资源索引

- `engine.py` 提供离线 CLI 与演示数据。
- `test_engine.py` 使用标准库 unittest 验证边界与命令行。
