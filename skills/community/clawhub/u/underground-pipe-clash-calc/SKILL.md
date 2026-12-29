---
name: underground-pipe-clash-calc
display_name: "燃气/电力/给排水/通信地下三维管线净距规范校验与交叉碰撞风险分级审计器"
version: "1.0.0"
description: "Audit finite 3D utility segments for clashes, clearance and road cover using proposed limits."
description_zh: "按拟议矩阵筛查地下直管段碰撞、水平或垂直净距与覆土不足，生成分级清单。"
---
# 地下管线净距与覆土筛查

适用于综合管线排布初筛、交叉点复核和施工前风险排查。仅供辅助筛查，非最终审计结论。GB 50289 仅作参考，所有限值须经项目复核。下表和判级规则均为**拟议 / PENDING_POLICY_PARAM**，示意值不代表标准原文、法定下限或项目许可。

## 命令

Python 3.10+，在仓库根目录运行。用 `-h` 或 `--help` 查看帮助。`--demo` 与 `--input` 必选其一，`--format` 可选 json 或 md，默认 md。正常返回 0，指定 `--strict-exit` 且有 CRITICAL 时返回 2，仅 WARNING 仍为 0。输入或参数错误返回 1，错误写入标准错误流。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input pipes.json --format json --strict-exit
```

## 输入示例 pipes.json

```json
{
  "road_z": 0,
  "pipes": [
    {"id":"A","type":"gas","start":[0,0,-2],"end":[10,0,-2],"diameter":"0.4"},
    {"id":"B","type":"power","start":[4,-2,-1.5],"end":[4,2,-1.5],"diameter":"0.2"}
  ]
}
```

示例应得水平 -0.3、垂直 0.2、三维 0.2，垂直下限 0.5，清单为 CRITICAL / VERTICAL，严格模式返回 2。

UTF-8 JSON 可带 BOM。上述字段全部必填，拒绝额外字段和重复键。长度和坐标单位为米，数值用普通十进制 JSON 数字或字符串，允许负号，整数部分 1 至 9 位，可带 1 至 6 位小数，禁用指数、布尔值和非有限数。

- `road_z` 是全域水平路面高程，`pipes` 是 1 至 200 个独立管段组成的数组。
- `id` 是唯一脱敏编号，匹配 `[A-Z][A-Z0-9]{0,9}`。`type` 限下表六个小写代码。
- `start` 和 `end` 是同一局部直角坐标系下互异的中心线端点 [x,y,z]，z 向上，方向可逆。`diameter` 为正外径，含需计入的外护层。

## 拟议 / PENDING_POLICY_PARAM 限值（米）

每格为水平 / 垂直，矩阵对称，末列为覆土下限。

|类型|gas|power|water|sewage|heat|telecom|覆土|
|---|---|---|---|---|---|---|---|
|gas 燃气|1/0.3|1/0.5|1/0.3|1/0.3|1.5/0.5|1/0.3|0.9|
|power 高压电力|—|0.5/0.2|0.5/0.3|0.5/0.3|1/0.5|0.5/0.3|0.7|
|water 给水|—|—|0.5/0.2|1/0.4|1/0.3|0.5/0.2|0.7|
|sewage 排水|—|—|—|0.5/0.2|1/0.3|0.5/0.2|0.7|
|heat 热力|—|—|—|—|1/0.3|1/0.3|0.8|
|telecom 通信|—|—|—|—|—|0.5/0.2|0.6|

## 计算及边界

逐对求有限中心线段在 XY 平面和三维空间的最短距离。检查参数方形内部驻点、四边截断投影与角点。垂直距离取平面最近点对应的高差绝对值，存在多个最近点时取其间最小绝对高差，包含高差变号处。三项距离均减去两外半径之和得到净距。三维距离独立求解，不能由另外两项净距合成。

|条件（管对自上而下优先）|判定|
|---|---|
|三维净距 ≤ 0|COLLISION，CRITICAL，含相切|
|水平净距 > 0 且低于水平限值|HORIZONTAL|
|水平净距 ≤ 0 且垂直净距低于垂直限值|VERTICAL|
|无碰撞且选定方向净距等于或高于限值|PASS，OK|
|覆土 = 路面高程 − 较高端点高程 − 外半径，结果 ≤ 0|COVER，CRITICAL|
|覆土 > 0 且低于下限|COVER，WARNING|
|覆土等于或高于下限|OK|

HORIZONTAL 和 VERTICAL 涉及任一 gas 或 power 时为 CRITICAL，其余为 WARNING。覆土逐段单独判定。采用等半径球沿直线扫掠的模型，端部为半球。投影外缘分离时只审水平，即使高差大也可能提示水平不足。未识别连通接头、曲线、变径、道路坡度、压力等级、防护措施或属地例外，需人工复核。

## JSON 输出

- 根对象含 `title`、`policy`、`disclaimer` 三个文本字段、`road_z` 和三个数组 `covers`、`pairs`、`clashes`。所有度量为定点字符串，零统一为 "0"。Decimal 精度 320 位，平方距离交叉相乘比较，开方用 Decimal.sqrt()，展示按 ROUND_HALF_UP 最多保留 12 位小数，舍入不参与判级。
- `covers[]` 按编号排序，含 `id`、`type`、`cover`、`min_cover`、`level`。
- `pairs[]` 按编号组合排序，含 `ids`（两个编号的数组）、`horizontal`、`vertical`、`spatial`、`min_horizontal`、`min_vertical`、`axis`（horizontal 或 vertical，由水平净距正负及零决定）、`level`、`code`。
- `clashes[]` 只列风险，含 `ids`（覆土一项编号，管对两项）、`level`、`code`。等级依次为 CRITICAL、WARNING，同级碰撞优先，再按编号数组排序。无风险返回空数组。等级和代码见边界表。
