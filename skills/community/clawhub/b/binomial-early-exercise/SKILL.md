---
name: binomial-early-exercise
display_name: "美式期权提前行权边界"
version: "1.0.0"
description: "Price American puts on a recombining binomial tree and identify strict early exercise nodes."
description_zh: "用十进制二叉树复核美式看跌期权价值、提前行权节点和权重冲突。"
---
# 美式期权提前行权边界

适用于给定每期固定因子、总增长率的离散模型复核。仅作模型复核辅助工具，不构成最终审计结论或投资建议。
不校准市场参数，不计分红、交易成本或路径限制，不推断连续时间边界。
未经确认的参数及输入限制均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。将下列 UTF-8 JSON 保存为 `case.json`，也可用 `--input -` 从标准输入读取。两种输入均允许 UTF-8 BOM。

```json
{"spot":100,"strike":100,"up":"1.2","down":"0.8","gross_rate":"1.05","steps":2}
```

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

仅当 `--input` 的参数值恰为 `-` 时读取标准输入。要读取名为 `-` 的文件，请使用 `--input ./-` 或该文件的绝对路径。文件读取失败时返回 1，不回退到标准输入。

示例上涨权重为 `0.62500000`，根节点价值为 `7.99`。唯一提前行权节点在第 1 期，上涨 0 次，标的价 80.00，行权价值 20.00，继续持有价值 15.24。

`--demo` 和 `--input 路径` 必须二选一。`--format json|md` 默认 md。`--strict-exit` 使任一 CRITICAL 返回 2，内置演示含正常、因子相等和权重越界场景，严格模式返回 2。其他有效运行返回 0。输入或参数错误返回 1，错误写入标准错误流。`-h` 或 `--help` 查看帮助。

## JSON 输入

单场景对象仅含下表六个必填字段。批量对象仅含 `scenarios` 数组（1 至 10 项），每项额外必填唯一字符串 `id`，限 1 至 40 个 ASCII 字母、数字、下划线或连字符，区分大小写。拒绝重复键和额外字段，任一格式错误使整批失败。

|字段|含义和范围|
|---|---|
|spot|初始标的价，非负|
|strike|行权价，非负，与标的同单位|
|up|上涨乘数，正数，须大于或等于 down|
|down|下跌乘数，正数|
|gross_rate|每期总增长因子 R，正数，5% 对应 1.05|
|steps|期数，1 至 100 的整数，接受 2.00 等整数值|

六项均接受普通 JSON 十进制数或同样写法的字符串。整数部分最多 18 位，小数部分最多 12 位。负零归零，拒绝多余前导零、数字字符串内的空白、科学计数法（数值和字符串）、非有限值和布尔值。场景 ID 和数字字符串均拒绝 C0、DEL、C1 控制字符。

## 规则与边界

令 u、d 为上下乘数，t 为期数，j 为上涨次数。节点标的价为 spot × u^j × d^(t−j)。到期价值为 I = max(行权价 − 标的价, 0)。上涨权重 p = (R−d)/(u−d)。从末期向前计算 C = ((1−p) × 下子节点价值 + p × 上子节点价值)/R，节点价值取 max(I,C)。

|条件|处理|
|---|---|
|u = d|CRITICAL，EQUAL_FACTORS，权重为空|
|p < 0 或 p > 1|CRITICAL，WEIGHT_OUT_OF_RANGE，保留显示权重|
|p = 0、p = 1 或介于两者之间|正常回溯，保留整棵树，包括零概率节点|
|到期前 I > C|记录提前行权节点，每期最高入选标的价为离散边界|
|I = C 或 I < C，或已到期|不记录|

使用 Decimal 共同分母比较，输出按 ROUND_HALF_UP 舍入。显示同值时仍以未舍入比较为准。

## JSON 输出

根对象含字符串 `title`、`policy`、`disclaimer` 和按输入顺序排列的 `scenarios` 数组。每项包含下列字段。

|字段|类型和内容|
|---|---|
|id、steps|字符串场景标识（单场景为 base）、整数期数|
|up_weight|8 位小数字符串，因子相等时为 null|
|put_value|2 位小数字符串，CRITICAL 时为 null|
|exercise_nodes|按 step、up_moves 升序的数组，冲突或无入选节点时为空|
|alerts|正常为空数组，冲突时含一个对象，字符串 level 为 CRITICAL，code 见上表，message 为中文说明|

每个节点含从 0 起算的整数 `step`、`up_moves`，以及 2 位小数字符串 `spot`（节点标的价）、`intrinsic`（行权价值）、`continuation`（继续持有价值）。冲突仅暂停该场景估值。

## 资源索引

- `engine.py` 提供 CLI、输入校验、估值与报告。
- `test_engine.py` 包含模型、边界和命令行回归测试。
