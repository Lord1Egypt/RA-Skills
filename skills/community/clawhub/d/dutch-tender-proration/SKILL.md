---
name: dutch-tender-proration
display_name: "债券回购零碎持仓优先分配"
version: "1.0.0"
description: "Reserve eligible full tenders, prorate whole lots and reconcile reported acceptances."
description_zh: "对已筛选的债券回购申报逐户试算优先分配、整手配售与退回数量。"
---
# 债券回购零碎持仓优先分配

仅作辅助工具，不构成最终审计结论或交割指令。所有参数及优先规则均为拟议 / PENDING_POLICY_PARAM。
适用于已完成价格筛选、资格核实及同户汇总的单一回购池。工具不定价，不识别关联账户，不验证外部记录。

## 使用示例

在仓库根目录使用 Python 3.10+。输入二选一，默认输出 md，支持 -h 或 --help。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

case.json 示例（UTF-8，可带 BOM）

```json
{
  "lot_size": "100",
  "cap": 700,
  "priority_cutoff": 200,
  "holders": [
    {"id": "A", "holding": 200, "tender": 200},
    {"id": "B", "holding": 400, "tender": 400, "reported_accepted": 300},
    {"id": "C", "holding": 500, "tender": 400}
  ]
}
```

A 优先接受 2 手。B、C 各先分 2 手，余数相同，B 再得 1 手。合计接受 7 手，退回 3 手，仅 WARNING，退出 0。
演示将 B 的报送接受量改为 200，触发 CRITICAL，严格模式退出 2。

## 输入与边界

根对象必填 lot_size（每手数量）、cap（回购上限）、priority_cutoff（总持仓优先门槛）、holders（非空数组）。
每户必填 id、holding（总持仓）、tender（申报量），可选 reported_accepted（报送接受量，仅用于核对）。
id 为唯一字符串，限 1 至 64 个 ASCII 字母、数字、下划线、点、短横线或 U+4E00 至 U+9FFF 汉字。
禁止重复键、多余字段及控制字符。所有数量使用相同单位，接受非负普通十进制 JSON 数字或数字字符串，
整数部分 1 至 40 位，小数部分如有为 1 至 18 位，仅用 ASCII 数字，负零归零，不接受指数、正号、布尔或非有限值。

|条件|处理|
|---|---|
|每手数量 ≤ 0，或其他数量不是其整数倍|输入无效|
|报送接受量 > 申报量，或申报量 > 总持仓|输入无效|
|总持仓小于或等于门槛且全额申报、申报量为正|优先全收|
|总持仓大于门槛、部分申报或零申报|普通池，零申报不获配|
|优先手数 > 上限手数|CRITICAL PRIORITY_OVER_CAP，停止分配|
|优先手数 = 上限手数|普通池接受零手|
|优先手数 < 上限手数|普通池最多使用剩余额度，需求不足则全收|
|有退回|WARNING PARTIAL_FILL|
|报送接受量与试算不同|CRITICAL ACCEPTED_CONFLICT，保留试算|

普通池超额时，以剩余手数乘逐户申报手数，除以普通池总申报手数，取整商。
按精确余数降序、id 区分大小写按 Unicode 码点升序，每户最多补一手，直到额度用尽。
逐户申报量等于接受量加退回量。Decimal 使用 ROUND_HALF_UP，整手分配前不舍入，数量精确展示，去末尾小数零。

## 输出

JSON 根对象包含 policy（参数标记）、disclaimer（用途限制）、lot_size、cap、priority_cutoff、
priority_lots（优先申报手数）及以下字段。所有数量和手数输出为十进制字符串。

- alerts 为数组，每项含 level（WARNING 或 CRITICAL）、code、message，均为字符串。
- allocations 按 id 升序排列，每项含 id、holding、tender、reported_accepted（未提供为 null）、
  priority（布尔）、tender_lots、accepted_lots、returned_lots（申报、接受、退回手数）、accepted、returned（接受量、退回量）。
- totals 含 tender_lots、accepted_lots、returned_lots、unused_lots（未用手数）。优先超限时 totals 为 null，allocations 为空数组。

md 输出中文参数、提示及可用的逐户对账和汇总。输入或参数错误写入标准错误并退出 1。
有效报告默认退出 0，启用 --strict-exit 后有 CRITICAL 退出 2，其余退出 0。

## 资源索引

- engine.py 提供命令行和内置演示。
- test_engine.py 覆盖分配、输入校验、文档示例与命令行。
