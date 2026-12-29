---
name: battery-soc-arbitrage
display_name: "储能离散电量套利排程"
version: "1.0.0"
description: "Optimize battery cash flow over discrete energy states with directional losses and an exact terminal target."
description_zh: "按分时购售电价、充放电限额与效率求最优排程，检查终值可达性和效率冲突。"
---
# 储能离散电量套利排程

用于分时套利试算和期末备电复核。场景参数与限额均为 **拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，须人工复核，不构成最终审计结论或调度指令。
不计待机损耗、衰减、需量费、税费及期末残值，不校验外部电网约束。

## 使用示例

在技能目录运行，Python 3.10+，仅标准库。将下方 JSON 保存为 input.json，或用 `--input -` 读取标准输入。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input PATH` 必选其一。`--format json|md` 默认 md。
有效报告默认返回 0。加 `--strict-exit` 时任一 CRITICAL 返回 2，否则返回 0。
演示含可行循环和不可达备电目标，严格模式返回 2。参数、文件或输入格式错误返回 1，错误写入 stderr。

```json
{
  "cases": [{
    "id": "循环",
    "states": [0, 1, 2],
    "initial": 0,
    "target": 0,
    "charge_eff": "0.8",
    "discharge_eff": "0.9",
    "intervals": [
      {"id":"谷段","order":1,"buy":1,"sell":1,"charge_limit":1,"discharge_limit":1},
      {"id":"峰段","order":2,"buy":2,"sell":3,"charge_limit":1,"discharge_limit":1}
    ]
  }]
}
```

示例路径 0 → 1 → 0，购电 1.25 kWh，售电 0.9 kWh，净现金流 1.45 元，动作 2 次。

## 输入契约

UTF-8 JSON，可带 BOM。示例列出全部字段，均必填，不接受重复键或额外字段。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 18 位，小数部分如有为 1 至 12 位。
仅允许 ASCII 数字、可选前导负号和小数点，拒绝布尔、空白、指数及非有限值。负零归零。
两个层级的 id 均为 1 至 48 个英文字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字，同级唯一。

|字段|约束与单位|
|---|---|
|cases|1 至 16 个独立场景，各自包含 id 和下列场景字段|
|states|1 至 128 个严格递增的非负电池电量，单位 kWh|
|initial / target|非负 kWh，初值须在状态集中，终值须精确达到|
|charge_eff / discharge_eff|全场景固定的充电、放电效率，按比例输入|
|intervals|1 至 512 个时段，按数组顺序计算，每段含 id 和以下字段|
|order|非负整数序号，严格递增，允许间隔|
|buy / sell|电网侧购、售单价，元/kWh，允许负价|
|charge_limit / discharge_limit|本段电池侧可增加、可减少的最大 kWh，非负，已包含时长因素|

## 判定边界与优化

|条件|处理|
|---|---|
|效率 ≤ 0 或 > 1|CRITICAL / INVALID_EFFICIENCY，暂停该场景|
|0 < 效率 ≤ 1|参与计算，1 表示无损|
|电量变化量绝对值小于或等于对应限额|允许，零变化为待机|
|变化量绝对值超过对应限额|排除该状态对|
|目标不在最终可达集合内，包括不在状态集内|CRITICAL / UNREACHABLE_TARGET，不替换目标|

每段枚举上一段可达起点与全部终点。令 Δ 为终点减起点。
购电量为 max(Δ, 0) / charge_eff，售电量为 max(−Δ, 0) × discharge_eff。
净现金流为售电收入减购电成本。每段只允许一个方向。
动态规划按终点保留累计净现金流最大者，等额取电量变化次数最少者，仍相同取较小前驱电量。
比较前统一乘以正的充电效率以消去除法，按最优前驱回溯。时间复杂度 O(时段数 × 状态数²)。

## JSON 输出

- 根对象含 skill_id、policy、disclaimer 和按输入顺序排列的 cases。
- 各场景含 id、initial、target、pair_counts（逐段可达状态对整数个数，含待机）、reachable_end（升序可达终值数组）、total_cash（最大净现金流）、moves（整数动作次数）、schedule 和 alerts。
- schedule 各行含 id、order、start、end、grid_import、grid_export、cash，依次为时段标识、序号、起止电量、购售电量和本段净现金流。
- alerts 正常为空数组，冲突项含 level（CRITICAL）、code 和 message。冲突时 total_cash、moves 为 null，schedule 为空数组。效率冲突时 pair_counts 和 reachable_end 也为空数组。
- 除整数计数外，数值均为普通十进制字符串，去掉小数尾零。金额保留至分，电网电量至 6 位小数，均按 ROUND_HALF_UP。合计独立舍入，可能与逐段展示值之和略有差异。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示与中文报告。
- `test_engine.py` 覆盖规则边界、穷举对照、文档示例及命令行退出码。
