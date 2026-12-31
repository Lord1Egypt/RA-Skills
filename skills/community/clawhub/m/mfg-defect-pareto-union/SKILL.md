---
name: mfg-defect-pareto-union
display_name: "多工位缺陷重叠良率核算"
version: "1.0.0"
description: "Invert inclusive defect intersections, calculate first-pass yield and rank single-defect recovery."
description_zh: "由完整交集还原互斥缺陷件数，核算首检良率并按单项消缺可恢复件数排序。"
---
# 多工位缺陷重叠良率核算

适用于同一批次、同一首检口径下的工位缺陷复核及改善顺序评估。仅作辅助核算，不作为最终审计或放行依据。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 `input.json`。

```json
{
  "lot_size": "100.00",
  "defects": ["A", "B"],
  "intersections": [
    {"defects": ["A"], "count": 12},
    {"defects": ["B"], "count": "9"},
    {"defects": ["B", "A"], "count": 5}
  ],
  "min_yield_pct": "84"
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例输入中仅 A 有 7 件，仅 B 有 4 件，两者兼有 5 件。并集 16 件，首检合格 84 件，良率 84.00%，恰好达到拟议下限，无告警。内置演示为虚构数据，良率 93.10%，低于拟议下限 95%。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
正常退出 0。加 `--strict-exit` 后有 CRITICAL 返回 2，无严重告警返回 0。
参数、读入或结构错误始终返回 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

## JSON 输入

UTF-8 对象，可带 BOM。各层禁止重复键、未知字段和缺失必填项。

|字段|类型和约束|
|---|---|
|lot_size|正整数批量，单位为件|
|defects|1 至 12 个不同 ID 的数组，区分大小写。每个 ID 为 1 至 32 个 Unicode 字母或数字、下划线或短横线，支持中文|
|intersections|数组，每个非空子集恰好一行，共 2ⁿ−1 行，零件数也须填报|
|intersections[].defects|非空 ID 子集，内部不得重复，顺序不影响组合身份|
|intersections[].count|非负整数，统计同时具备所列全部缺陷的件数，含具备额外缺陷的件|
|min_yield_pct|可选，0 至 100 的百分数，省略则不设下限。拟议 / PENDING_POLICY_PARAM|

数值接受 JSON 数字或普通十进制字符串，含符号和小数点最多 64 字符。字符串格式为 `-?[0-9]+(?:\.[0-9]+)?`。拒绝负数（负零归零）、科学计数法、非有限值、布尔值和空白。整数允许纯零小数部分。

## 规则与边界

依缺陷数降序处理组合，每个互斥格等于包含交集减去所有严格超集的互斥件数。将其从每个非空真子集扣除一次。所有互斥件数之和为并集。首检合格件数为批量减并集，直通良率为首检合格件数除以批量再乘 100%。

|检查项|小于|等于|大于|
|---|---|---|---|
|互斥格与 0|NEGATIVE_EXCLUSIVE|保留零格|计入并集|
|并集与批量|有合格件|良率为零|UNION_EXCEEDS_LOT|
|原始良率与拟议下限|LOW_YIELD|通过|通过|

三种告警均为 CRITICAL。前两种冲突遇首项即拒绝核算。下限按精确交叉乘积比较，保留可复核结果。仅输出良率按 ROUND_HALF_UP 保留两位小数。
假设消除某一项后其他缺陷不变，只有该项的单缺陷互斥件可恢复。排名不预测整改效果，不能替代逐件追溯，也不支持缺失交集推算或跨批混算。

## JSON 输出

- `title`、`disclaimer`、`policy` 分别为标题、辅助工具声明、拟议 / PENDING_POLICY_PARAM。
- `lot_size` 为批量，`min_yield_pct` 为拟议下限或 null。所有件数为整数字符串，百分数为不带百分号的十进制字符串。
- `alerts` 为对象数组，每项含 `level`、`code`、`message` 三个字符串，无告警为空数组。
- `result` 数量冲突时为 null，否则为下表对象。

|字段|含义|
|---|---|
|union_count、first_pass_good、yield_pct|缺陷并集件数、首检合格件数、直通良率百分数|
|patterns|数组，每项含 defects（升序 ID 数组）、inclusive（包含交集件数）、exclusive（互斥件数）。按组合大小降序，同大小按 ID 序列字典序升序|
|ranking|数组，每项含 defect（ID）、recovered_units（单项可恢复件数）。按件数降序，同值按 ID 字典序升序|

## 资源索引

- `engine.py` 提供命令行、脱敏演示与双格式报告。
- `test_engine.py` 提供标准库单元测试及命令行验证。
