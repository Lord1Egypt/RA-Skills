---
name: grid-two-zone-dispatch
display_name: "双区电力调度与联络线拥塞测算"
version: "1.0.0"
description: "Compare hourly integer-MW dispatch against a pooled generation baseline."
description_zh: "按小时测算双区最低发电成本、联络线潮流和拥塞增支，识别供电不可行时段。"
---
# 双区电力调度与联络线拥塞测算

适用于给定两区小时负荷、机组容量块、边际成本与双向限额的方案复核。
联络线限额为拟议 / PENDING_POLICY_PARAM。仅作辅助测算，不构成实际调度指令或最终审计结论。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
有效输入默认返回 0。启用 `--strict-exit` 后任一小时 CRITICAL 返回 2，其余返回 0。
参数或输入错误返回 1，错误写入标准错误。以上两条演示命令依次返回 2 和 0。

将以下内容保存为 UTF-8 的 input.json（允许 BOM），第三条命令返回 0。

```json
{
  "tie_limit_mw": 2,
  "generators": [
    {"id": "A1", "zone": "A", "capacity_mw": 10, "marginal_cost": "20.50"},
    {"id": "B1", "zone": "B", "capacity_mw": 6, "marginal_cost": 30}
  ],
  "hours": [
    {"hour": 1, "load_a_mw": 3, "load_b_mw": 5}
  ]
}
```

示例结果为 WARNING（CONGESTION），潮流 2 MW，A1、B1 分别发电 5、3 MW。
最低成本 192.50 元，无约束成本 164.00 元，拥塞成本 28.50 元。

## 输入约定

上例列出全部字段，均必填。拒绝多余字段、重复键和空数组。

|字段|约束|
|---|---|
|tie_limit_mw|双向对称限额 T，非负整数 MW|
|generators[].id|非空可打印字符串，无首尾空白，全局唯一，区分大小写|
|generators[].zone|字符串 A 或 B，允许某区无机组|
|generators[].capacity_mw|机组容量，非负整数 MW|
|generators[].marginal_cost|非负边际成本，元/MWh|
|hours[].hour|严格递增的非负整数时序号，允许跳号|
|hours[].load_a_mw、load_b_mw|两区负荷，非负整数 MW|

数值可用 JSON 数字或普通十进制字符串（可带负号，整数和小数部分各最多 40 位）。
拒绝布尔值、空白、指数和非有限数。负零归零，整数允许全零小数部分。

## 计算规则与边界

每条记录独立对应一小时。机组按边际成本、ID 的 Unicode 顺序升序出力，末块按需取用。
合并两区机组供应 A+B 得到无约束成本。正潮流从 A 到 B。
在 −T 至 T 内按整数 MW 递增枚举，先以两区容量 Ca、Cb 裁去不可行两端。
本地需求分别为 A+f、B−f。同成本保留最小 f。

|条件（按顺序判断）|status / reason|
|---|---|
|A+B > Ca+Cb|CRITICAL / TOTAL_SHORTAGE|
|max(−T,−A,B−Cb) > min(T,B,Ca−A)|CRITICAL / TIE_SHORTAGE|
|可行下界 ≤ 上界，最低成本 > 无约束成本|WARNING / CONGESTION|
|可行下界 ≤ 上界，最低成本 = 无约束成本|OK / NONE|

上下界相等时仍计算该点。触及限额本身不触发告警。
拥塞成本为最低成本减无约束成本。先精确比较和求差，再分别按 ROUND_HALF_UP 保留两位，微小增支可能显示 0.00。

## 输出

JSON 根对象含 policy（限额标记）、disclaimer（辅助声明）、tie_limit_mw 和 hours 数组。
所有数值均以普通十进制字符串输出，整数无小数位。每个小时含以下字段。

|字段|含义|
|---|---|
|hour、load_a_mw、load_b_mw|时序号和两区负荷|
|status、reason|上表状态和原因|
|flow_mw、dispatch_mw|有符号潮流及机组 ID 到正出力 MW 的映射，零负荷为空对象|
|minimum_cost、unconstrained_cost、congestion_cost|受限最低成本、无约束成本、拥塞成本，单位元|

不可行时潮流、出力映射、最低成本及拥塞成本为 null。仅总容量不足时无约束成本也为 null。
Markdown 展示逐小时负荷、潮流、三项成本、状态和中文原因，空值用 — 表示，机组明细见 JSON。

不计网损、启停、爬坡、备用及跨时段约束。耗时随可行整数潮流数和机组数增长，适合有限规模枚举。

## 资源索引

- `engine.py` 提供命令行、内置演示与报告。
- `test_engine.py` 校验边界、异常输入、文档示例及退出码。
