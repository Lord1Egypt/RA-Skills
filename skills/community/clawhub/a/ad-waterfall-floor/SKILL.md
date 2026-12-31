---
name: ad-waterfall-floor
display_name: "广告串行填充底价优化"
version: "1.0.0"
description: "Optimize ordered ad partner floors by backward induction and verify revenue with forward reach."
description_zh: "按固定渠道顺序选择期望净收益最高的底价组合，核算兜底流量与成本。"
---
# 广告串行填充底价优化

适用于固定顺序的广告串行请求。仅供辅助测算，不构成最终审计结论或收益承诺。
所有未确认参数与上限均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

从仓库根目录运行。必须二选一使用 `--demo` 或 `--input <path.json>`。
`--format json|md` 默认 json，`--strict-exit` 可选，`-h/--help` 查看帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

将以下 UTF-8 JSON 保存为 case.json。示例选择底价 7、3，净收益 5.375，
两位舍入结果 5.38，兜底前未填充率 0.25，恰等于上限，退出 0。
内置演示将上限改为 0.2，严格模式退出 2。

```json
{
  "fallback_cpm": 2,
  "max_miss": "0.25",
  "partners": [
    {"id": "渠道甲", "candidates": [
      {"floor": 4, "fill": 0.8, "net_cpm": 5, "attempt_cost": "0.1"},
      {"floor": 7, "fill": 0.5, "net_cpm": 8, "attempt_cost": "0.1"}
    ]},
    {"id": "渠道乙", "candidates": [
      {"floor": 3, "fill": "0.5", "net_cpm": 4, "attempt_cost": "0.05"},
      {"floor": 5, "fill": "0.2", "net_cpm": 6, "attempt_cost": "0.05"}
    ]}
  ]
}
```

## 输入约定

仅接受所列字段，禁止重复键。除 max_miss 外均必填。
数值为非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 30 位，
可选小数部分 1 至 12 位。负零归零，拒绝布尔、指数、空白及非有限值。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

|层级|字段|含义|
|---|---|---|
|根对象|fallback_cpm|每千次进入兜底的预期净收益|
|根对象|max_miss|可选，兜底前未填充率上限，无默认值|
|根对象|partners|非空合作方对象数组，按请求先后排列|
|合作方|id|唯一非空字符串，仅限英文字母、数字、汉字 U+4E00 至 U+9FFF、点、下划线、连字符|
|合作方|candidates|非空候选对象数组，顺序任意|
|候选|floor|底价，同渠道按数值唯一|
|候选|fill|到达本渠道后的条件填充率|
|候选|net_cpm|每千次成功填充的净收入，未扣本次尝试成本|
|候选|attempt_cost|每千次到达的尝试成本，无论填充与否|

## 计算与边界

1. 从兜底值 V = fallback_cpm 逆序处理。每个候选价值为
   `fill × net_cpm + (1 − fill) × V − attempt_cost`。取最大值更新 V，同值取低底价。
2. 从到达率 R = 1 顺序处理。填充占比 F = R × fill，净贡献为
   `F × net_cpm − R × attempt_cost`，下一到达率为 R − F。
3. 最终 R 为兜底前未填充率。净贡献合计加 R × fallback_cpm 应等于首层 V。
   选价和预警使用精确 Decimal，仅 revenue_rounded 按 ROUND_HALF_UP 舍入至分。

|条件|结果|
|---|---|
|fill 或 max_miss 小于 0 或大于 1|输入无效|
|fill 等于 0 或 1|全部继续或全部填充，均扣到达成本|
|未设上限或最终 R 小于、等于上限|无告警|
|最终 R 大于上限|CRITICAL，代码 MISS_LIMIT|

正常退出 0。仅开启严格模式时 CRITICAL 退出 2。输入或参数错误退出 1，错误写入 stderr。

## JSON 输出

根对象中 title、policy、disclaimer 为标题、参数状态与辅助声明字符串。
所有数值均为无指数十进制字符串，省略无意义尾零。

- fallback_cpm、max_miss 回显参数，未设上限时 max_miss 为 null。
- rows 为顺序数组，每项含 id、floor、fill、net_cpm、attempt_cost，
  以及 value（到达后含后续的期望净值）、reach（到达率）、filled（填充占比）、
  contribution（本层净贡献）。
- pre_fallback_miss 为兜底前未填充率，misses_per_1000 为每千次初始请求进入兜底的期望次数。
- fallback_revenue、revenue、revenue_rounded 分别为每千次初始请求的兜底收益、总净收益、舍入总净收益。
- alerts 为空数组或含一个对象，level、code、message 分别表示级别、代码、中文说明。

JSON 中的 id 保留原值。Markdown 表格将渠道 id 显示为行内代码，避免将 `__A__` 渲染为加粗的 `A`。

假设各层条件参数固定、金额同币种。不重排或主动跳过渠道，不推断底价与净 CPM 的关系。
即使到达率为零也列出条件最优底价。上限只用于事后提示，不参与求解。

## 资源索引

- `engine.py` 命令行引擎与演示
- `test_engine.py` 单元测试及进程内命令行验证，无需创建子进程
