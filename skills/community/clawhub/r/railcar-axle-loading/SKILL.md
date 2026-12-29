---
name: railcar-axle-loading
display_name: "铁路货车轴重与装载偏心核验"
version: "1.0.0"
description: "Offline two-support worksheet for freight wagon reactions, axle loads and lateral offsets."
description_zh: "按自重、货件重心和给定轴分配比例逐车核验静载轴重与横向偏心。"
---
# 铁路货车轴重与装载偏心核验

适用于离线装载工作表复核。全部规则、分配假设和限值均为**拟议 / PENDING_POLICY_PARAM**。
仅作静载核算辅助工具，须经专业复核，不构成最终审计结论或放行依据。

## 使用示例

在本目录运行 Python 3.10+，无需安装依赖。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input worksheet.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0，加 `--strict-exit` 后任一 CRITICAL 退出 2，仅 WARNING 或无告警退出 0。
参数或输入错误退出 1，错误写入 stderr。演示包含正常车和超限车。

将以下内容保存为 UTF-8 的 worksheet.json。示例总质量 80 t，a、b 反力各 40 t，
轴重依次为 18、22、20、20 t，偏心 30 mm，告警为空，严格模式退出 0。

```json
{
  "wagons": [{
    "id": "车甲",
    "tare": {"mass_t": 20, "x_m": 5, "y_mm": 0},
    "cargo": [{"id": "货甲", "mass_t": 60, "x_m": 5, "y_mm": 40}],
    "a": {"x_m": 0, "shares": ["0.45", "0.55"]},
    "b": {"x_m": 10, "shares": [0.5, 0.5]},
    "axle_limit_t": 22,
    "offset_limit_mm": 30
  }]
}
```

## JSON 输入

所有字段必填，拒绝多余或重复键。数值用普通十进制 JSON 数字或字符串，可带负号，
整数部分 1 至 18 位，小数部分如有须为 1 至 6 位，均限 ASCII 数字。拒绝布尔、指数、非有限值与空白。
id 为 1 至 64 个汉字（U+4E00 至 U+9FFF）、英文字母、ASCII 数字、下划线或短横线，区分大小写。
字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

|层级|字段及要求|
|---|---|
|根对象|wagons 为 1 至 1000 辆车的对象数组|
|车|id 全表唯一，tare 自重对象，cargo 货件对象数组（0 至 10000 件），a、b 为支点对象|
|车|axle_limit_t 为每轴正限值（t），offset_limit_mm 为非负偏心限值（mm）|
|tare、cargo 各项|mass_t 正质量（t），x_m 同一纵向原点下的有符号坐标（m），y_mm 相对车辆中心线的有符号横向偏移（mm），正方向全车一致|
|cargo 各项|另含车内唯一 id|
|a、b|x_m 支点纵坐标，a 严格小于 b。shares 按轴序给出 1 至 32 个正比例，各架独立求和必须恰为 1|

## 计算与边界

自重和全部货件均参与求和。记总质量 W，跨距 L = xb − xa。
内向质量矩 Ma = Σm(x − xa)，Mb = Σm(xb − x)，横向质量矩 T = Σmy。
两架理论反力按吨当量计，Ra = Mb/L，Rb = Ma/L。单轴理论轴重为所属架反力乘对应比例。
合成偏心为 T/W。Decimal 精度 100，比较时交叉相乘，显示时 ROUND_HALF_UP 至多六位小数，
去尾零并将负零归零。各项独立舍入，显示合计可能有尾差。

|核验量|小于界值|等于界值|大于界值|
|---|---|---|---|
|单轴轴重与轴限值|无|无|CRITICAL AXLE_OVERLOAD|
|偏心绝对值与偏心限值|无|无|CRITICAL OFFSET|
|支点反力与零|CRITICAL UPLIFT|WARNING ZERO_REACTION|无|

单件允许越过支点。负反力表明双支承假设失效，保留带符号理论值仅供排查。
不校验车体轮廓、轮重、动态冲击、加固或线路条件。限值与分配比例须由专业人员核实。

## Markdown 输出

按输入顺序逐车列出核算结果、支点与轴重表及该车告警。二级标题用行内代码原样显示车辆 id，
例如 `A` 与 `__A__` 渲染后仍可区分。JSON 中的 id 保留输入原值。

## JSON 输出

- 根对象含 title、policy、disclaimer 三个字符串及按输入顺序排列的 wagons 数组。
- 每车含 id、total_t（W）、moment_a_tm（Ma）、moment_b_tm（Mb）、lateral_moment_tmm（T）、
  offset_mm、axle_limit_t、offset_limit_mm、a、b、alerts。
- a、b 各含 x_m、shares 数组、reaction_t 和同序的 axle_loads_t 数组。所有数值输出为十进制字符串。
- alerts 为对象数组，每项含 level、code（见表）及中文 message，轴号从 1 起。无告警时为空数组。

## 资源索引

- `engine.py` 离线 CLI、演示数据及报告生成。
- `test_engine.py` 单元测试与命令行回归测试。
- `SKILL.md` 输入输出约定与使用示例。
