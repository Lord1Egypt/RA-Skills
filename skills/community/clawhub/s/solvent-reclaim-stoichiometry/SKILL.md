---
name: solvent-reclaim-stoichiometry
display_name: "化工批次收率与溶剂回收核算"
version: "1.0.0"
description: "Reconcile offline batch records against supplied stoichiometry and solvent balances."
description_zh: "离线复核批次领料折纯、理论产量、验收收率及溶剂差额，定位需复查的批次。"
---
# 化工批次收率与溶剂回收核算

适用于已结束批次的台账复核。仅作事后核算辅助工具，须由专业人员复核，不构成最终审计结论。
全部核算规则、默认及自定义阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录用 Python 3.10+ 运行。将下方输入示例保存为 `batch.json`。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input batch.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--input` 仅可指定一次，即使路径相同，
重复指定也会在读取文件前返回 1，不输出报告。多批次请放入同一文件的 `batches` 数组。
`--format json|md` 默认 md。重复指定 `--format` 时每次取值都必须有效，以最后一次为准。
重复 `--demo` 或 `--strict-exit` 与指定一次效果相同。
有效输入通常返回 0。使用 `--strict-exit` 时任一 CRITICAL 返回 2（含演示），
仅 WARNING 或无告警返回 0。参数、文件或数据无效返回 1，错误写入标准错误。
`-h` 或 `--help` 显示帮助。

```json
{
  "thresholds": {"min_yield_pct": "90", "max_variance_pct": 2},
  "batches": [{
    "batch_id": "A",
    "materials": [
      {"material_id":"甲","issued_kg":125,"purity_pct":80,"coefficient":2,"kg_per_kmol":50},
      {"material_id":"乙","issued_kg":55,"purity_pct":100,"coefficient":1,"kg_per_kmol":50}
    ],
    "product": {"coefficient":1,"kg_per_kmol":150,"accepted_kg":144},
    "solvent": {"issued_kg":200,"recovered_kg":188,"recorded_loss_kg":10}
  }]
}
```

示例折纯量为 100、55 kg，甲限量，理论产量 150 kg，收率 96%。
溶剂回收率 94%，未解释差额 2 kg（1%），无告警，返回 0。

## 输入约定

UTF-8 JSON（可带 BOM），结构如例。除 `thresholds` 对象及其中各项可省略外，所有字段必填。
不允许额外键、重复键或空数组。键名和字符串值均不允许 C0、DEL 或 C1 控制字符
（U+0000 至 U+001F、U+007F 至 U+009F），包括通过 JSON 转义写入的字符。
无时间字段，按输入顺序独立核算。

- `batches` 为批次数组，`batch_id` 全局唯一。`materials` 为反应物数组，`material_id` 批内唯一。
  标识区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字。
- 数值用 JSON 数字或普通十进制字符串，整数部分 1 至 18 位，可选小数部分 1 至 6 位，均为 ASCII 数字。
  只接受非负值，负零归零。JSON 数字和数值字符串均拒绝科学计数法（`e` 或 `E`）。
  拒绝布尔、非有限数、数值内的空白和加号。
- 反应物和目标产物 `product` 的 `coefficient` 是同一反应式的正摩尔系数，
  `kg_per_kmol` 是正摩尔质量（kg/kmol）。目标产物系数乘摩尔质量不得超过各反应物对应乘积之和。
- 反应物 `issued_kg` 为正领用量，`purity_pct` 在 (0,100]。产物 `accepted_kg` 为同一纯基准验收量，可为零。
- `solvent` 按单一溶剂同一质量基准记账，`issued_kg` 为正领用量，`recovered_kg` 为回收量，
  `recorded_loss_kg` 为已记录损耗，后二者可为零。溶剂不重复列入反应物。
- `thresholds.min_yield_pct` 默认 90，`thresholds.max_variance_pct` 默认 2，均在 [0,100]。

## 核算与边界

折纯量 = 领用量 × 纯度百分数 ÷ 100。各反应物折纯量除以各自（摩尔质量 × 系数），
最小商对应全部限量组分。理论产量 = 最小商 × 目标产物系数 × 目标产物摩尔质量。
收率 = 验收量 ÷ 理论产量 × 100%。未解释差额 = 溶剂领用 − 回收 − 记录损耗。
回收率和差额率分别用回收量和带符号差额除以溶剂领用量，再乘 100%。

|判定项|小于|等于|大于|
|---|---|---|---|
|收率与下限|WARNING LOW_YIELD|通过|通过|
|验收与理论产量|通过|通过|CRITICAL OVER_YIELD|
|差额与零|CRITICAL SOLVENT_CONFLICT|通过|检查上限|
|非负差额率与上限|通过|通过|CRITICAL HIGH_VARIANCE|

各项通过仅指该项。使用 Decimal，比较时交叉相乘，展示按 ROUND_HALF_UP 保留最多 6 位小数，
去掉末尾小数零。极小正数可能显示为 0，判定使用未舍入值。

## 报告输出

Markdown 在批次标题、组分表和限量组分列表中对每个标识使用行内代码，
使 `__A__` 与 `A` 等标识在 GFM 渲染后仍可区分。JSON 保留原始标识。

### JSON 输出

- 根对象含 `title`（标题）、`policy`（拟议标记）、`disclaimer`（复核说明）、
  `thresholds`（两个生效阈值，同输入键）、`batches`（结果数组）。所有数值均为十进制字符串。
- 每批含 `batch_id`、`materials`（每项为 `material_id` 和折纯量 `pure_kg`）、
  `limiting_ids`（限量标识数组）、理论量 `theoretical_kg`、验收量 `accepted_kg`、
  收率 `yield_pct`、`solvent`、`alerts`。
- `solvent` 含输入的三个同名质量字段及差额 `variance_kg`、回收率 `recovery_pct`、差额率 `variance_pct`。
- `alerts` 为告警数组，每项含 `level`、`code`（见边界表）、`message`（中文说明），无告警时为空数组。

仅支持单反应、单目标产物和无跨批结转的溶剂台账。系数、组分完整性与称量基准由使用方核实。
差额不能直接认定为实际损失。工具不推断反应式、不提供生产操作建议。

## 资源索引

- `engine.py` 提供命令行、内置脱敏演示及报告。
- `test_engine.py` 提供标准库单元测试，在当前进程内调用 CLI 入口验证输出和退出码。
