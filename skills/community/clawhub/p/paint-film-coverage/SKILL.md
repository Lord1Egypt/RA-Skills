---
name: paint-film-coverage
display_name: "涂层干膜耗漆与桶数测算"
version: "1.0.0"
description: "Estimate paint volume, whole cans and unused litres separately for incompatible coatings."
description_zh: "按面积、干膜厚度、体积固含率、转移效率和桶容量测算各涂层耗漆与余量。"
---
# 涂层干膜耗漆与桶数测算

适用于备料、采购复核和参数排查。仅供辅助测算，不构成最终审计或采购结论。
未确认的项目参数或阈值均为拟议 / PENDING_POLICY_PARAM。工具不设额外损耗或安全库存阈值。

## 使用示例

在仓库根目录运行。将下列示例保存为 UTF-8 文件 `input.json`。

```json
{
  "coatings": [
    {"id":"底涂","area_m2":1200,"dry_microns":75,"solids_fraction":"0.6","transfer_efficiency":0.8,"can_litres":20},
    {"id":"面涂","area_m2":1200,"dry_microns":50,"solids_fraction":"0.6","transfer_efficiency":0.8,"can_litres":20}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件应返回 0。底涂耗漆 187.500 L，购 10 桶，余 12.500 L。面涂耗漆 125.000 L，购 7 桶，余 15.000 L。
内置演示另含一条比例超限且效率为零的记录，严格模式返回 2。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 成功返回 0。指定 `--strict-exit` 且有 CRITICAL 时返回 2，仍输出报告。输入、文件或参数错误返回 1，错误送至标准错误流。

## JSON 输入

根对象仅含非空数组 `coatings`。每项为下表六个必填字段组成的对象。禁止重复键和额外字段。
数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 24 位，小数部分如有则为 1 至 12 位，仅用 ASCII 数字。
拒绝负值、布尔值、空白包围的数字、正号、指数及非有限值。负零按零处理。

|字段|含义与边界|
|---|---|
|id|脱敏字符串，去两端空白后非空且区分大小写唯一，禁止 C0、DEL、C1、行分隔符、段分隔符及孤立代理码位|
|area_m2|施工面积，平方米，≥ 0|
|dry_microns|目标干膜厚度，微米，≥ 0|
|solids_fraction|体积固含率，> 0 且 ≤ 1|
|transfer_efficiency|转移效率，> 0 且 ≤ 1|
|can_litres|每桶升数，> 0|

## 规则与边界

每个 ID 视为独立且互不兼容的涂料，余漆不跨行抵扣。相同配方及工况的可合并面积由输入方预先汇总。
干膜升数 = 面积 × 厚度 ÷ 1000。耗漆升数 = 干膜升数 ÷（体积固含率 × 转移效率）。
桶数按未舍入耗漆量除以每桶升数向上取整。采购升数 = 桶数 × 每桶升数。余漆升数 = 采购升数 − 耗漆升数。

|条件|结果|
|---|---|
|除数为零|CRITICAL，ZERO_DIVISOR|
|任一比例 > 1|CRITICAL，FRACTION_ABOVE_ONE|
|比例恰为 1|按 100% 计算|
|除数有效且面积或厚度为零|0 桶，余量为零|
|耗漆量略低于、等于、略高于一桶|分别购 1、1、2 桶|

每个冲突字段单独报警，跳过对应涂层，保留其余有效结果。格式错误或负值使整份输入无效。
仅输出时按 ROUND_HALF_UP 保留三位小数，各升数独立舍入，显示值相减可能有尾差。

## JSON 输出

- `skill_id` 固定为 `440_paint_film_coverage`，`policy` 为 `拟议 / PENDING_POLICY_PARAM`，`disclaimer` 为辅助测算声明，均为字符串。
- `results` 按输入顺序列出有效项。每项含字符串 `id`、整数 `cans` 和四个升数字符串 `dry_litres`（干膜）、`required_litres`（耗漆）、`purchased_litres`（采购）、`unused_litres`（余漆）。
- `alerts` 为数组，无冲突时为空。每项均含字符串 `level`（CRITICAL）、`id`、`field`（冲突字段）、`code`（上表代码）、`message`（中文原因）。

## 资源索引

- `engine.py` 提供离线 CLI 与中文 Markdown 报告。
- `test_engine.py` 覆盖公式、边界、输入校验和命令行退出码。
