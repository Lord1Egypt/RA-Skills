---
name: earthwork-mass-haul
display_name: "土石方调配与超运距费用核算"
version: "1.0.0"
description: "Calculate forward FIFO earthwork allocation, borrow, waste and excess haul charges."
description_zh: "按桩距核算压实方量、顺向调配和超运距费用，复核申报金额。"
---
# 土石方调配与超运距费用核算

适用于逐站挖填平衡、运输计量和费用申报复核。仅作辅助核算，不构成最终审计或结算依据。
折算系数、免费运距、单价与预警规则均为**拟议 / PENDING_POLICY_PARAM**，须按项目文件确认。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 `input.json`（支持 BOM）。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "yield": "0.9",
  "free_haul_m": 100,
  "unit_rate": "0.02",
  "declared_fee": "120.00",
  "stations": [
    {"id": "A", "distance_m": 0, "cut_m3": 100, "fill_m3": 10},
    {"id": "B", "distance_m": 100, "cut_m3": 0, "fill_m3": 50},
    {"id": "C", "distance_m": 300, "cut_m3": 0, "fill_m3": 30}
  ]
}
```

示例匹配 90 m³，只有 A 到 C 计费，30 × 200 × 0.02 = 120.00 元，无预警，返回 0。
内置演示另含借方、弃方及金额冲突，核算 156.00 元，申报 90.00 元。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认返回 0。`--strict-exit` 遇 CRITICAL 返回 2，无预警或仅 WARNING 返回 0。
参数或输入无效时向标准错误输出错误信息并返回 1。`-h` 或 `--help` 显示帮助。

## 输入 JSON

对象字段均必填，唯 `declared_fee` 可省略。拒绝重复键及多余字段。
数值可为 JSON 数字或普通十进制字符串，非负，整数部分 1 至 24 位，可带 1 至 12 位小数。
仅用 ASCII 数字，不接受空白、正号、布尔值、指数、非有限数。负零归零。

|字段|含义|
|---|---|
|yield|每单位原挖方折成压实方的系数，必须大于 0|
|free_haul_m|每笔匹配的免费运距，m|
|unit_rate|单价，元/(m³·m)|
|declared_fee|可选申报总额，元，整数最多 104 位，小数最多 2 位|
|stations|含 1 至 100000 个站点对象的数组|
|stations[].id|唯一字符串，区分大小写，1 至 64 个 Unicode 字母数字、下划线、加号或减号|
|stations[].distance_m|距起点的累计距离，m，严格递增|
|stations[].cut_m3|原挖方，m³|
|stations[].fill_m3|压实填方，m³|

## 规则与边界

本站折算挖方 = 原挖方 × yield，先入队，再按来源先进先出抵扣本站填方。
累计挖填差只累计折算挖方减填方，库存仅含尚未使用的折算挖方。
借方即时补缺，后站不倒运。末站库存按来源列为弃方。借弃方均不计外运费用。
运距为去向桩距减来源桩距。每笔费用 = 匹配量 × 超距 × 单价。
使用 Decimal 精确累计，仅总费用用 ROUND_HALF_UP 舍入至分。

|判定|小于|等于|大于|
|---|---|---|---|
|运距相对免费运距|超距为零|超距为零|差值计费|
|入队后库存相对填方|缺口借方，WARNING BORROW|恰好用完|结转，末站有余则 WARNING WASTE|
|申报额相对核算总额|CRITICAL FEE_CONFLICT|无冲突|CRITICAL FEE_CONFLICT|

省略申报额时不比对。不考虑逆向运输、道路绕行、料质分类或最优路径。

## 输出 JSON

所有数值均为普通十进制字符串，申报额及核算总额固定两位小数，其他数值去除小数末尾零。

- `title`、`policy`、`disclaimer` 分别为标题、拟议标记、辅助核算声明。
- `parameters` 含 `yield`、`free_haul_m`、`unit_rate`、`declared_fee`（未提供为 null）。
- `stations[]` 保留四个站点输入字段，另含 `usable_m3` 折算挖方、`balance_m3` 累计挖填差、
  `borrow_m3` 本站借方、`stock_m3` 本站填筑后库存。
- `matches[]` 含 `source` 来源 ID、`destination` 去向 ID、`volume_m3` 匹配量、
  `haul_m` 运距、`excess_m` 超距、`fee_exact` 未舍入费用（元）。
- `waste[]` 含 `source` 来源 ID、`volume_m3` 弃方量。
- `totals` 含 `usable_m3`、`fill_m3`、`matched_m3`、`borrow_m3`、`waste_m3`、
  `balance_m3`，依次为折算挖方、填方、匹配、借方、弃方、最终挖填差，
  以及 `excess_m3_m` 超运量（m³·m）、`fee` 核算总额（元）。
- `alerts[]` 含 `level` 级别、`code` 代码及 `message` 中文提示。无预警时为空数组。

## 资源索引

- `engine.py` 提供命令行、核算和中文 Markdown 报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
