---
name: franchise-territory-buffer
display_name: "加盟商圈保护与选址冲突"
version: "1.0.0"
description: "Check offline planar franchise buffers on a review date and rank feasible candidate subsets by contribution."
description_zh: "用于加盟网点拓展初筛，核对存量保护期、候选点互斥关系及可行组合贡献。"
---
# 加盟商圈保护与选址冲突

仅作选址辅助工具，不构成最终审计结论，须由专业人员复核。
所有保护规则、半径、日期、阈值及排序口径均为拟议 / PENDING_POLICY_PARAM。
先核实脱敏数据、平面坐标系和贡献口径，再检查冲突明细和可行组合。

## 使用示例

从仓库根目录使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sites.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--input` 只能指定一次，重复指定会在读取文件前返回 1，
与路径是否相同、文件是否存在及参数顺序无关。`--format json|md` 默认 md。
输入或命令错误返回 1，错误写入标准错误。成功输出返回 0，启用 `--strict-exit` 时 CRITICAL 返回 2。
演示含冲突。以下 sites.json 示例返回 0，首选组合 A、B 贡献 12.75。

```json
{
  "as_of": "2026-06-01",
  "boundary": "exclusive",
  "existing": [
    {"id":"E1","x":0,"y":0,"radius":500,"start":"2026-01-01","end":"2026-06-01"}
  ],
  "candidates": [
    {"id":"A","x":300,"y":400,"radius":200,"contribution":"7.25"},
    {"id":"B","x":500,"y":400,"radius":100,"contribution":5.5}
  ]
}
```

## 输入约定

UTF-8 JSON 对象，允许文件头 BOM。以下字段全部必填，拒绝多余字段及重复键。

|字段|类型与含义|
|---|---|
|as_of|评审日字符串，所有日期均为有效 YYYY-MM-DD|
|boundary|字符串 inclusive 或 exclusive，全局适用|
|existing|存量点对象数组，0 至 500 条，每项含 id、x、y、radius、start、end|
|candidates|候选点对象数组，1 至 12 条，每项含 id、x、y、radius、contribution|
|id|全局唯一匿名字符串，1 至 24 位，大写英文字母开头，仅大写英文字母、数字、短横线|
|x、y|同一平面坐标系下的有符号米数|
|radius|非负保护半径，单位米|
|start、end|存量保护首末日期，允许相同，禁止倒置|
|contribution|非负贡献值，所有候选点采用相同单位和周期|

数值接受 JSON 数字或十进制字符串，允许前导负号，整数部分 1 至 18 位，可选小数部分 1 至 6 位。
拒绝布尔值、含空白的数值字符串和非有限值。JSON 数字和数值字符串均拒绝科学计数法。负零归零。
文件路径、JSON 键和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），
包括 JSON 转义后解码出的控制字符。字符串外可使用标准 JSON 排版空白。

## 判定与边界

按评审日单日快照评估。仅 start ≤ as_of ≤ end 的存量点生效，仅检查其自身保护圈。
候选点视为同日拟开业，两者任一保护圈命中即互斥。即使已受存量限制，仍列出候选点对冲突。
距离平方取横纵坐标差的平方和，与各自半径平方直接比较。Decimal 精度 64，ROUND_HALF_UP，限定范围内无需舍入。

|距离平方与半径平方|inclusive|exclusive|
|---|---|---|
|小于|命中|命中|
|等于（含同址零半径）|命中|不命中|
|大于|不命中|不命中|

剔除受存量限制的点，再穷举无互斥对的非空组合，最多 4095 组。
贡献合计降序，同分按组内升序 ID 序列的字典序升序，短前缀优先。超出输入规模直接报错。
不核验合同效力、坐标来源或贡献真实性，不考虑存量点之间的冲突、路网距离、经纬度转换及未来日期变化。

## JSON 输出

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议 / PENDING_POLICY_PARAM 标记、辅助工具声明，均为字符串|
|as_of、boundary|评审日及边界模式字符串|
|active、inactive|有效及保护期外存量 ID 数组|
|radius_sq|全部 ID 到半径平方的映射|
|level|有冲突为 CRITICAL，否则有保护期外点为 WARNING，其余为 OK|
|conflicts|冲突对象数组，先存量后候选，各类按点对 ID 排序|
|conflicts[].kind、ids|existing 对应 [存量 ID, 候选 ID]，pair 对应两个升序候选 ID|
|conflicts[].distance_sq、owners|距离平方、命中保护圈所属 ID 数组|
|blocked|受存量限制的候选 ID 升序数组|
|ranking|按名次排列的对象数组，每项 ids 为候选 ID 数组，total 为贡献合计，无可行组合时为空数组|

平方量单位为平方米。所有输出数值均为去除小数末尾零的普通十进制字符串。
Markdown 汇总等级、保护状态、冲突证据与组合排名。

## 资源索引

- `engine.py` 提供命令行、内置演示与报告。
- `test_engine.py` 提供边界、输入、组合及命令行回归测试，全部在当前进程内运行。
