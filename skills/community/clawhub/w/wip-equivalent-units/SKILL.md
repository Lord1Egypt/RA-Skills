---
name: wip-equivalent-units
display_name: "在产品约当产量与成本分配"
version: "1.0.1"
description: "Reconcile production units and allocate weighted-average costs by category."
description_zh: "按成本类别核对约当产量，以加权平均法分配完工和期末在产品成本。"
---
# 在产品约当产量与成本分配

适用于月末生产数量核对、分项约当产量测算和成本复核。
仅作成本分配辅助工具，不构成最终审计结论。
完工程度等未确认参数统一标为拟议 / PENDING_POLICY_PARAM，无内置业务预警阈值。

## 使用示例

在仓库根目录运行，Python 3.10+，仅使用标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 json。
`-h` 或 `--help` 查看帮助。演示含平衡批甲和差额为 1 件的批乙。
正常返回 0，指定 `--strict-exit` 且出现 CRITICAL 时返回 2，仍输出报告。
参数、文件或数据无效时整份拒绝，错误写入标准错误并返回 1。

以下为 input.json，预期合计分配率 15.00000000，完工 1500.00 元，期末 250.00 元。

```json
{
  "batches": [
    {
      "id": "甲",
      "opening": 20,
      "started": 100,
      "finished": 100,
      "ending": 20,
      "categories": [
        {"id": "材料", "fraction": 1, "opening_cost": 200, "added_cost": 1000},
        {"id": "加工", "fraction": "0.5", "opening_cost": 100, "added_cost": 450}
      ]
    }
  ]
}
```

## 输入约定

UTF-8 JSON，可带 BOM。示例所有字段必填，不允许额外或重复字段。
根对象 batches 以及每批 categories 均为非空对象数组。
id 为非空字符串，仅含 Unicode 字母、数字、下划线、点或短横线（Python 正则 `[\w.-]+` 全匹配），
区分大小写，批次内类别 ID 唯一，整份输入批次 ID 唯一。
字段名和字符串值均不允许 C0、DEL 和 C1 控制字符（U+0000–001F、U+007F–009F），包括 JSON 转义后的控制字符。

数值可为 JSON 数字或普通十进制字符串，均须匹配 `-?[0-9]{1,40}(?:\.[0-9]{1,40})?`。
仅数字字符串允许整数部分有前导零。两种形式均拒绝科学计数法（e 或 E）、前置正号和非有限数。
不接受布尔值或含空白的数字字符串。负零归零。小数末尾零计入 40 位长度限制，但不计入有效小数位。

|字段或条件|有效边界与规则|越界处理|
|---|---|---|
|opening / started / finished / ending|期初、本期投入、完工、期末件数，均为非负整数|无效|
|opening + started − finished − ending|等于 0 才分配|小于或大于 0 均报 CRITICAL，仅暂停该批|
|fraction|期末该类完工程度，0 至 1 含端点|无效|
|opening_cost / added_cost|期初与新增成本，非负，精确到分，单位元|无效|
|约当产量|完工件数 + 期末件数 × 该类完工程度，必须大于 0|即使成本为零或数量冲突也拒绝零分母|

每类成本池为期初成本加新增成本。各池除以对应约当产量得到分配率。
合计分配率为各类未舍入分配率之和。计算时先合并约当产量相同的成本池，再将不同分母两两通分，
用 Decimal 保留精确的分子和分母。类别明细仍逐项输出，无预设类别数上限。
完工件数乘未舍入的合计分配率，以 ROUND_HALF_UP 舍入到分。总成本扣除完工成本即期末成本。
各类及合计分配率分别以 ROUND_HALF_UP 保留 8 位小数，仅供展示，不参与回算。
各批独立，不处理损耗、返工或先进先出法，不核实完工程度和原始凭证。

## 输出约定

JSON 所有数值均为普通十进制字符串。件数和比例去除小数末尾零，金额固定两位。
Markdown 按批显示核对结果与可用分配明细。告警、批次标题和类别表中的 ID 均用行内代码原样显示。

- 根对象含 title、policy、disclaimer 三个文本字段，以及 batches 和 alerts 数组。
- batches 按输入顺序返回 id、opening、started、finished、ending、difference（投入减产出）和 allocation。
- allocation 冲突时为 null，否则含 categories 数组、total_cost（总成本）、summed_rate（合计分配率）、finished_cost（完工成本）、ending_cost（期末成本）。
- 输出 categories 逐项含 id、fraction、pool（成本池）、equivalent_units（约当产量）、rate（分配率）。
- alerts 无冲突时为空数组，否则每项含 level（CRITICAL）、code（UNIT_CONFLICT）、batch_id 和 message（中文提示）。

## 资源索引

- `engine.py` 计算和命令行入口
- `test_engine.py` 单元测试、示例和命令行验证
- `SKILL.md` 输入输出与判定说明
