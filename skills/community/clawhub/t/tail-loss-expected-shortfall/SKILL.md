---
name: tail-loss-expected-shortfall
display_name: "投资组合尾部期望损失测算"
version: "1.0.0"
description: "Compute discrete weighted expected shortfall with fractional cutoff and reconciled desk contributions."
description_zh: "按情景概率截取最差尾部，计算组合期望损失并核对交易台贡献。"
---
# 投资组合尾部期望损失测算

适用于离散压力情景复核、尾部损失归因和拟议限额检查。仅为辅助测算工具，不构成最终审计结论或投资建议。
置信度和限额均为拟议 / PENDING_POLICY_PARAM。工具不验证情景真实性、概率估计或监管适用性。

## 使用示例

在仓库根目录运行，文件输入示例可保存为 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "confidence": "0.95",
  "es_limit": 90000,
  "scenarios": [
    {"id": "常态", "weight": "0.90", "desks": {"甲": 1200, "乙": 800}},
    {"id": "承压", "weight": "0.08", "desks": {"甲": 50000, "乙": 30000}},
    {"id": "极端", "weight": "0.02", "desks": {"甲": 90000, "乙": 30000}}
  ]
}
```

示例与演示相同。极端情景取 0.02，承压情景取 0.03，常态取 0。
加权损失为 4800，组合 ES 为 96000，甲贡献 66000，乙贡献 30000。状态 CRITICAL，严格模式退出 2。

## 命令与输入

- `--demo` 与 `--input <path.json>` 必选其一，文件为 UTF-8，可带 BOM。
- `--format json|md` 默认 md。可选 `--strict-exit`。使用 `-h` 或 `--help` 查看帮助。
- 根对象必填 confidence（置信度 c）、scenarios（非空数组），可选 es_limit（非负 ES 限额，无默认值）。
- 每个情景恰含 id（唯一字符串）、weight（非负概率）、desks（非空对象，交易台 ID 映射到非负损失）。
  各情景交易台集合须一致，无损失填 0。金额使用同一单位，组合 ES 与交易台贡献舍入至 0.01，情景损失和加权损失保留原精度。此口径不支持负损失或收益抵扣。
- ID 区分大小写，非空，无首尾空白、C0、DEL、C1、行分隔符、段分隔符或代理码点。禁止重复键和额外字段。
- 数值可用 JSON 数字或普通十进制字符串，可带负号表示负零，整数与小数部分各最多 60 位。
  JSON 数字和数值字符串均禁止科学计数法（e 或 E）。不接受布尔值、数值内的空白、非有限数或百分号。概率用比例值。

## 算法与边界

逐情景加总交易台损失，按损失降序、同损失按 ID 的 Unicode 码点升序排列。
依次取原权重与剩余尾部概率的较小值，直至用完 1−c。其余行保留，纳入权重为零。
组合与各台均用同一组纳入权重，损失加权求和后除以 1−c。先核对未舍入加权和。
Decimal 按 ROUND_HALF_UP 舍入至分。若独立舍入后合计偏低，优先给低估最多的台加一分；
偏高则优先从高估最多的台减一分。误差相同按交易台 ID 升序，每台最多调整一分，再核对合计。

|条件|结果|普通退出码|严格退出码|
|---|---|---|---|
|c ≤ 0 或 c ≥ 1、权重和不精确等于 1、其他输入或参数错误|标准错误输出错误信息|1|1|
|未配置限额或未舍入 ES < 限额|OK|0|0|
|未舍入 ES = 限额|WARNING|0|0|
|未舍入 ES > 限额|CRITICAL|0|2|

## Markdown 输出

默认报告列出情景排序与截取、交易台贡献及合计。通常在交易台表末行显示合计。
若交易台 ID 为“合计”，表内保留该交易台的原名和贡献，组合总额改在表格下方单独显示为“交易台贡献合计”。JSON 中的交易台 ID 始终保持原样。

## JSON 输出

所有数值输出为无指数十进制字符串，去掉小数末尾零，负零归一为 0。

|字段|含义|
|---|---|
|title、policy、disclaimer|中文标题、拟议参数标识、辅助工具声明，均为字符串|
|status|OK、WARNING 或 CRITICAL|
|confidence、es_limit|置信度与限额，缺省限额输出 null|
|tail_mass、weighted_tail_loss|尾部概率与除法前的加权损失|
|expected_shortfall|舍入后的组合 ES|
|scenarios|排序后的全量数组，每项含 id、loss（组合损失）、weight、tail_weight（纳入权重）|
|desk_contributions|交易台 ID 到调平后贡献的对象|

## 资源索引

- [engine.py](engine.py) 提供 Python 3.10+ 标准库 CLI 和内置演示。
- [test_engine.py](test_engine.py) 在当前进程内测试边界、示例及命令行退出码，使用内存字节流模拟输入文件，不创建临时文件。
