---
name: flight-fuel-tankering
display_name: "航段额外载油与加油成本比选"
version: "1.0.0"
description: "Compare discrete fuel uplifts against zero using burn, spare capacity, next demand and fuel prices."
description_zh: "按额外耗油比例、两端余量、下一航段需求与两地油价，比较各档载油的净节省。"
---
# 航段额外载油与加油成本比选

适用于已知两端价格与余量、需要从固定加油档位中选择方案的场景。
全部输入参数和限制均为拟议 / PENDING_POLICY_PARAM。
仅作成本比选辅助工具，不构成最终审计结论或飞行放行依据。
本模型假设额外耗油比例固定，未核验载重平衡、安全储备、天气或实际运行要求。

## 使用示例

在仓库根目录使用 Python 3.10+，将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "burn_fraction": "0.05",
  "departure_spare_kg": 1200,
  "arrival_spare_kg": 1000,
  "next_need_kg": 950,
  "origin_price_per_kg": "5.2",
  "arrival_price_per_kg": 6,
  "options": [
    {"id": "A", "uplift_kg": 500},
    {"id": "B", "uplift_kg": 1000}
  ]
}
```

示例返回 OK，best_id 为 B，送达 950 kg，出发成本 5200 元，少支出 5700 元，净节省 500 元。
演示另含两个超限档位，仍选 B。三个命令依次返回 0、0、2。

`--demo` 和 `--input <路径>` 必选其一，`--input -` 从标准输入读取 UTF-8 JSON。
`--format` 可选 json 或 md，默认 md。正常生成报告返回 0，启用 `--strict-exit` 后
任何 CRITICAL 返回 2，只有 WARN 或 OK 仍返回 0。参数或输入错误写入标准错误并返回 1。

## 输入与边界

根对象及方案对象仅接受示例中的全部字段，拒绝重复键。数值可用 JSON 数字或同形字符串，
非负，整数与小数部分各最多 64 位，负零归零。拒绝布尔值、非有限值、科学计数法、
空白、前导加号及多余前导零。位数与标识长度是解析格式限制。

|字段|含义与规则|
|---|---|
|burn_fraction|比例 b，0 ≤ b < 1，越界输入无效|
|departure_spare_kg|出发端可额外加油量，加油量大于它触发 DEPARTURE_SPACE|
|arrival_spare_kg|到达端剩余空间，送达量大于它触发 ARRIVAL_SPACE|
|next_need_kg|下一航段需加油量，送达量大于它触发 NEXT_NEED|
|origin_price_per_kg、arrival_price_per_kg|分别为出发端、到达端单价，元/kg|
|options|数组，可为空。每项含 id 和 uplift_kg（额外加油 kg）|
|id|区分大小写的唯一字符串，1 至 64 个 Unicode 字母数字、下划线、点或短横线，保留 ZERO|

送达量 = 加油量 × (1 − b)。出发成本 = 加油量 × 出发单价。
到达少支出 = 送达量 × 到达单价。净节省 = 到达少支出 − 出发成本。

|条件|处理|
|---|---|
|任一上限被突破|CRITICAL，记录全部超限原因，保留理论金额，整档排除，不截断|
|全部低于或等于上限，净节省为负|WARN，原因 LOSS|
|全部低于或等于上限，净节省为零或正|OK，无原因码|

自动首列 ZERO（不额外加油）。可行档按精确净节省最大、加油量最少、输入顺序最早依次选优。
仅最优净节省的舍入展示值使用 Decimal ROUND_HALF_UP 到分。

## JSON 输出

所有数值均为无指数、去除小数尾零的字符串。Markdown 展示相同结论和中文原因。

- title、policy、disclaimer 分别为标题、拟议参数标记和辅助工具声明。
- status 取所有行最高级别，顺序为 CRITICAL、WARN、OK。
- parameters 包含输入中除 options 外的六个数值字段。
- options 为 ZERO 及按原顺序排列的方案数组。每行含 id、uplift_kg、delivered_kg（送达 kg）、
  origin_cost（出发成本）、avoided_cost（到达少支出）、net_saving（净节省）、level（行级别）、
  reasons（上表原因码字符串数组，正常为空）。金额单位为元。
- best_id、best_net_saving、best_net_saving_rounded 分别为最优方案标识、精确净节省与按分舍入值。

## 资源索引

- `engine.py` 提供离线比选 CLI 与脱敏演示。
- `test_engine.py` 覆盖计算、输入校验、文档样例和 CLI 退出码。
