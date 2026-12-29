---
name: ts-forecast-err-bench-audit
display_name: "时间序列预测精度基准评测器（MAPE / sMAPE / WAPE / MASE / RMSE / Bias 与朴素基线对比）"
version: "1.0.0"
description: "Audit point and quantile forecasts against seasonal naive benchmarks with deterministic Decimal metrics."
description_zh: "对单条非负等间隔序列复核点预测、分位预测、季节朴素基准和系统偏差。"
---
# 时间序列预测精度基准评测器

适用于需求、负荷和非负财务量的模型验收与回测。仅供预测复核的辅助工具，不构成最终审计结论。
所有告警阈值和零尺度处置均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录中运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
```

将下列内容保存为 UTF-8 的 `sample.json`。此例 MAE 为 1，MASE 为 0.5，FVA 为 1，跟踪信号为 0，无告警。

```json
{
  "season": 1,
  "ts_limit": "4",
  "history": [
    {"id":"h1","date":"2025-02-01","actual":10},
    {"id":"h2","date":"2025-02-02","actual":12}
  ],
  "rows": [
    {"id":"r1","date":"2025-02-03","actual":14,"forecast":13,"p10":12,"p50":13,"p90":15},
    {"id":"r2","date":"2025-02-04","actual":16,"forecast":17,"p10":15,"p50":17,"p90":18}
  ]
}
```

`--demo` 与 `--input PATH` 必选其一。`--format` 可选 json（默认）或 md。
成功默认返回 0。启用 `--strict-exit` 后有 CRITICAL 返回 2，否则返回 0。演示同时含命中、低估和基准红线，严格模式返回 2。
参数、文件、数据无效时向标准错误输出提示并返回 1。`-h` / `--help` 查看帮助。

## 输入契约

所有层级拒绝重复键和额外字段。除标为可选外均必填。

|位置|字段与限制|
|---|---|
|根对象|season 为 JSON 整数，1 ≤ season < history 长度，单位为观测期。ts_limit 可选，正数，默认 4|
|history|训练数组，至少 season+1 条，最多 100000 条|
|rows|紧接训练期的评测数组，1 至 100000 条|
|两类记录|id 为全局唯一的 1 至 64 位 ASCII 字母、数字、下划线或短横线组合。date 为 YYYY-MM-DD，拼接后严格递增且间隔天数相同。actual 为实际值|
|仅 rows|forecast 为点预测。可选 p10、p50、p90，须全期全组提供或全部省略，逐期非降序，点预测独立于中位数|

实际值、预测值和 ts_limit 接受普通十进制 JSON 数或字符串，范围 0 至 10^15，小数最多 8 位，字符串整数部分最多 16 位。拒绝布尔值、指数、非有限数和负量，负零归零。
请预先对齐相同口径和单位。仅支持固定天数间隔，不自动填补、查找异常、训练模型或验证预测生成时点。

## 输出与计算

JSON 根字段为 policy（阈值标记）、disclaimer（辅助声明）、season、history_count（训练期数）、count（评测期数）、nonzero_count（非零实际值期数）、mase_limit、ts_limit、metrics、alerts。
周期和计数为整数，阈值和指标为普通十进制字符串，不可算或未提供的指标为 null。
Decimal 上下文 64 位有效数字，ROUND_HALF_UP，平方根使用 Decimal.sqrt() 的标准正确舍入。告警直接比较未除算的总量。
Markdown 指标最多展示 12 位有效数字，舍入时标记 ≈，临界值请查 JSON。alerts 为对象数组，每项含 level（WARN 或 CRITICAL）、code、message。

令 a 为实际值，f 为点预测，e = a − f，正误差表示低估。下表均在评测期求均值或总和，百分数已乘 100。

|metrics 字段|定义|
|---|---|
|mae、rmse|平均绝对误差、均方误差的平方根|
|mape_pct、mpe_pct|非零实际值期的 abs(e)/a、e/a 均值百分数，无有效期为 null|
|smape_pct|2 × abs(e)/(a+f) 的均值百分数，双零项按 0 计入|
|wape_pct|Σabs(e)/Σabs(a) 的百分数，总量为零时为 null|
|bias、cumulative_error|e 的均值、总和|
|tracking_signal|累计误差 / MAD，MAD 取 mae，完美预测时为 null|
|scale_mae、mase|在训练期对所有相隔 season 期的实际值求平均绝对差，MASE = mae / scale_mae，零尺度为 null|
|naive_mae|评测期每期取前 season 期实际值为预测的 MAE，可使用已观测的评测期历史|
|fva、fva_pct|naive_mae − mae 及其占 naive_mae 的百分数，正值表示改善，零基准时百分数为 null|
|pinball_p10、pinball_p50、pinball_p90|各分位 q 取 0.1、0.5、0.9，残差 u = a − 对应分位预测，求 max(q×u,(q−1)×u) 的均值|

## 告警边界（拟议 / PENDING_POLICY_PARAM）

|条件|结果|
|---|---|
|训练尺度正，MASE < 1 / = 1 / > 1|分别为通过 / CRITICAL MASE_LIMIT / CRITICAL MASE_LIMIT|
|训练尺度为零|WARN ZERO_SCALE，若 mae > 0 另报 CRITICAL ZERO_SCALE_LOSS|
|跟踪信号绝对值 < ts_limit 或不可算|无方向告警|
|跟踪信号 ≥ ts_limit / ≤ −ts_limit|WARN UNDER_FORECAST / OVER_FORECAST，含等号|
|存在零实际值 / naive_mae 为零|WARN ZERO_ACTUAL / ZERO_BASELINE|

MASE 参照训练期，FVA 参照评测期，两者可能给出不同方向。跟踪信号仅提示窗口内偏差风险，无法证明长期趋势或因果。

## 资源索引

- `engine.py` 提供计算、演示与命令行报告。
- `test_engine.py` 提供 unittest 回归测试。
- `SKILL.md` 说明接口、公式及边界。
