---
name: repo-substitution-cover
display_name: "回购换券折扣覆盖核算"
version: "1.0.0"
description: "Check post-release collateral and calculate the minimum incoming whole lots."
description_zh: "逐券扣减释放面值并折价，核验满足回购覆盖要求的最少换入手数。"
---
# 回购换券折扣覆盖核算

适用于同一估值时点、同一币种的一组持仓与单只换入券。覆盖要求与折扣率均为拟议 / PENDING_POLICY_PARAM。
仅供辅助核算，须人工复核，不构成最终审计结论。请自行核实全价、券种资格、面值口径及约定折扣，不校验行情、交收或可用库存。

## 使用示例

在技能目录使用 Python 3.10+。必选 `--demo` 或 `--input <path.json>` 之一，路径 `-` 表示标准输入。
可选 `--format json|md`（默认 json）、`--strict-exit`、`-h/--help`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

演示故意设置换入券折扣率为 100%，前两条分别返回 2、0。第三条使用以下 case.json，返回 0。

```json
{
  "required_cover": "1000",
  "holdings": [
    {"id":"A","units":1000,"release_units":200,"dirty_price":"101.25","haircut_pct":5},
    {"id":"B","units":100,"release_units":0,"dirty_price":100,"haircut_pct":10}
  ],
  "incoming": {"id":"C","lot_units":100,"dirty_price":100,"haircut_pct":10}
}
```

剩余覆盖 859.50 元，缺口 140.50 元。换入 1 手合计 949.50 元，2 手合计 1039.50 元，最少换入 2 手，面值 200。

## 输入约束

UTF-8 JSON 对象，示例全部字段必填，拒绝多余字段、重复键。数值为非负普通十进制数或数字字符串，整数部分 1 至 30 位，可带 1 至 12 位小数，负零归零。拒绝布尔值、指数、非有限值、空白或控制字符混入数值。

|字段|含义|
|---|---|
|required_cover|要求覆盖金额（元）|
|holdings|0 至 1000 个持仓对象，每项含 id、units（持有面值）、release_units（释放面值）、dirty_price、haircut_pct|
|incoming|换入对象含 id、lot_units（每手面值，须大于零）、dirty_price、haircut_pct|
|id|全局唯一，区分大小写，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|dirty_price|每百元面值的含息全价（元）|
|haircut_pct|扣减百分数，闭区间 [0,100]，5 表示扣除 5%|

## 规则与边界

各券剩余面值为 units 减 release_units。折后价值为面值 × 全价 ÷ 100 × (1 − 折扣率 ÷ 100)。逐券求和，换入每手按同式计算。全程 Decimal，金额仅展示时 ROUND_HALF_UP 到分。

|条件|处理|
|---|---|
|释放小于、等于、超过持有|分别计入余额、归零、报 CRITICAL NEGATIVE_HOLDING，冲突行覆盖及组合结果为 null|
|每手折后值为零|报 CRITICAL ZERO_LOT_VALUE，有缺口则无法补足，无缺口仍需 0 手|
|剩余覆盖等于或超过要求|只核验 0 手|
|剩余覆盖不足且每手价值为正|先试缺口整除每手价值的商，不足再加一手。列示最少手数及少一手的结果|

## 输出

JSON 顶层字段如下。金额为两位小数字符串，面值和手数为去尾零的十进制字符串。Markdown 为中文核算报告。

- `policy`、`disclaimer` 为参数状态及人工复核提示。
- `required_cover`、`remaining_cover`、`shortfall` 为要求、剩余、非负缺口。
- `holdings` 各项含 `id`、`remaining_units`（可为负）、`cover`。
- `incoming_id`、`lot_cover`、`minimum_lots`、`incoming_units` 为换入标识、每手覆盖、最少手数和换入面值。
- `checks` 按手数升序列出 `lots`、`cover`（换入后组合覆盖）、`meets_required`（布尔值，以未舍入值判断）。无法求解时为空数组，最少手数及换入面值为 null。
- `alerts` 各项含 `level`（CRITICAL）、`code`、`message`，无冲突为空数组。

正常返回 0。启用严格模式且有 CRITICAL 返回 2。参数、文件或输入格式错误写入标准错误，返回 1。

## 资源索引

- `engine.py` 离线核算与报告。
- `test_engine.py` 单元与命令行测试，运行 `python -X utf8 -m unittest -v test_engine`。
