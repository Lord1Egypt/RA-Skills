---
name: assembly-tolerance-stack
display_name: "装配公差链与间隙极限核验"
version: "1.0.0"
description: "Check worst-case linear assembly clearance against a closed band and rank weighted tolerance widths."
description_zh: "按带符号系数叠加尺寸极限，核验间隙上下限并排序公差贡献。"
---
# 装配公差链与间隙极限核验

适用于线性尺寸链设计复核、干涉排查和公差分配讨论。仅作装配设计辅助工具，不构成最终审核或验收结论。
间隙带一律标记为 **拟议 / PENDING_POLICY_PARAM**，须由使用方确认。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "clearance_band": {"min": "0.1", "max": "0.3"},
  "dimensions": [
    {"id": "孔", "coefficient": 1, "length": 20, "tol_lower": -0.04, "tol_upper": 0.06},
    {"id": "轴", "coefficient": -1, "length": "19.8", "tol_lower": "-0.04", "tol_upper": "0.06"}
  ]
}
```

示例间隙为 [0.1, 0.3] mm，恰好触及两端，无告警。两项宽度均为 0.1 mm，孔排在轴前。
内置演示另用三项尺寸，得到 [0.02, 0.31] mm，低于拟议下限 0.1 mm，严格模式返回 2。

- `--demo` 与 `--input <path.json>` 必选其一。支持 UTF-8 BOM。
- `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
- 成功默认返回 0。启用 `--strict-exit` 时有 CRITICAL 返回 2，否则返回 0。参数、文件或数据错误写入标准错误并返回 1。

## 输入约定

所有字段必填，拒绝未知字段与重复键。长度、偏差、间隙均为 mm。
数值接受 JSON 普通十进制数或字符串，整数部分 1 至 32 位，小数部分如有须 1 至 18 位，限 ASCII 数字。
字符串可带正负号。禁止空白、指数、布尔值和非有限数。

|字段|类型与规则|
|---|---|
|clearance_band|对象，min 和 max 为数值，允许负间隙，min ≤ max|
|dimensions|数组，1 至 10000 个尺寸对象|
|id|唯一字符串，区分大小写，1 至 64 个字符，允许 Unicode 字母数字、下划线、点、短横线和内部普通空格|
|coefficient|无量纲数值，允许负数、分数或零|
|length|非负名义长度|
|tol_lower、tol_upper|有符号偏差，允许同号，下偏差 ≤ 上偏差，名义长度加下偏差须非负|

## 计算与边界

每项将名义长度分别加上下偏差、上偏差，再将两个端点乘系数，按数值重排。
各项较小值之和为 L，较大值之和为 U。贡献宽度为乘系数后的较大值减较小值。
Decimal 精度 110，舍入模式 ROUND_HALF_UP，输入范围内计算及判断保留全部有效位。

|条件|结果|
|---|---|
|L < min|CRITICAL，BELOW_MIN|
|U > max|CRITICAL，ABOVE_MAX|
|L ≥ min 且 U ≤ max|无告警，包括端点相等和零宽区间|

两项越界独立判定，先报下限。假定各尺寸可独立到达极限，同一尺寸的重复作用应预先合并系数。
不处理统计分布、变形、相关约束或单位换算。

## JSON 输出

- title、policy、disclaimer 为标题、拟议参数标记和辅助工具声明字符串。
- clearance_band、clearance 均为含 min、max 的对象，分别表示允许带与计算区间。
- contributors 为按 width 降序排列的数组，同宽保持输入顺序。每项含 id、coefficient、length_min、length_max、contribution_min、contribution_max、width，依次表示标识、系数、长度两端、贡献两端和贡献宽度。
- alerts 为数组，每项含字符串 level（CRITICAL）、code 和 message（中文说明），无告警时为空数组。
- 输出数值均为普通十进制字符串，去除小数末尾多余零，负零统一为 "0"。

## 资源索引

- `engine.py` 提供命令行、区间计算和中文报告。
- `test_engine.py` 覆盖边界、输入校验、示例和命令行退出码。
