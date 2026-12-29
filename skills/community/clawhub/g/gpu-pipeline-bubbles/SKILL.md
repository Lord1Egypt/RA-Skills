---
name: gpu-pipeline-bubbles
display_name: "流水并行微批空泡测算"
version: "1.0.0"
description: "Estimate stage idle time and utilization for a flushed forward and backward pipeline."
description_zh: "按微批数与各阶段双向耗时测算流水线空泡，标记零耗时和低利用率。"
---
# 流水并行微批空泡测算

适用于评估微批配置、排查阶段负载失衡。仅为辅助测算工具，结果须经人工复核，不构成最终审计结论。

## 使用示例

在仓库根目录用 Python 3.10+ 运行，仅依赖标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input` 必选其一。`--format` 可选 json 或 md，默认 md。
`-h` 或 `--help` 查看帮助。输入或参数错误返回 1。成功默认返回 0，
加 `--strict-exit` 时有 CRITICAL 返回 2，仅 WARNING 或无提示仍返回 0。
演示含零耗时和低利用率，以上前两条命令分别返回 2、0。

将以下 UTF-8 JSON 保存为 case.json。第三条命令返回 0。

```json
{
  "batch_count": 2,
  "min_utilization_pct": "60",
  "stages": [
    {"id": "A", "forward_ms": 2, "backward_ms": 3},
    {"id": "B", "forward_ms": 4, "backward_ms": 1}
  ]
}
```

前向在 10 ms 清空，回传在 17 ms 结束。两阶段各忙碌 10 ms、空闲 7 ms，
利用率均为 58.82%，各产生一条 WARNING。

## 输入约束

对象禁止重复键及额外字段。数值可用 JSON 数字或相同写法的字符串，整数部分
1 至 18 位，无多余前导零，小数部分可省略或为 1 至 9 位。仅接受非负普通十进制，
负零归零，拒绝布尔值、空白、指数及非有限数。

|字段|约束|
|---|---|
|batch_count|必填，正整数，允许 2.00 等整数值|
|stages|必填，按前向顺序排列的非空数组，阶段数乘微批数最多 1000000（计算规模限制）|
|stages[].id|必填，唯一且区分大小写，1 至 64 个 Unicode 字母、数字、下划线、点或短横线|
|stages[].forward_ms、backward_ms|均必填，每微批前向、反向耗时，单位 ms|
|min_utilization_pct|可选，0 至 100，拟议 / PENDING_POLICY_PARAM，省略则不检查下限|

## 计算与边界

从 0 开始，按微批遍历阶段。每次完成时刻等于同微批上游完成时刻和本阶段上一微批完成时刻中的较晚者加本次耗时。
前向末阶段末微批完成后，反向以此为统一起点，倒序遍历微批与阶段，沿用同一递推。
两遍缺失的依赖取各自起点。全程采用 Decimal，输出按 ROUND_HALF_UP 舍入。
假设各阶段独占资源、每微批耗时固定，未单独模拟通信、重计算、优化器更新或交错调度。

|条件|结果|
|---|---|
|任一方向耗时小于 0 / 等于 0 / 大于 0|输入无效 / 每项 CRITICAL ZERO_RUNTIME / 该项正常|
|总耗时为 0|利用率为 null，跳过下限检查|
|未舍入利用率低于 / 等于 / 高于拟议下限|WARNING LOW_UTILIZATION / 正常 / 正常|

## JSON 输出

- title、policy、disclaimer 分别为标题、拟议 / PENDING_POLICY_PARAM 标记和人工复核声明。
- batch_count 为整数，min_utilization_pct 为十进制字符串或 null。
- flush_ms 为前向清空时刻，total_ms 为反向结束时刻。时间均为十进制字符串，最多 9 位小数，去除小数末尾零。
- stages 按输入顺序返回 id、forward_finish_ms、backward_finish_ms（两方向各自在该阶段的最终完成时刻，均从 0 计时）、
  busy_ms（微批数乘双向耗时之和）、idle_ms（总耗时减忙碌时间）、
  utilization_pct（忙碌时间占总耗时百分比，固定两位小数字符串或 null）。
- alerts 为数组，无提示时为空。每项含 level、code、id 和 field，field 为 forward_ms、backward_ms 或 utilization_pct。

## 资源索引

- `engine.py` 提供命令行、演示和报告。
- `test_engine.py` 提供标准库单元测试及命令行验证。
