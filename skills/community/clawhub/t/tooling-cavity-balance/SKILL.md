---
name: tooling-cavity-balance
display_name: "多腔模具配套产量平衡"
version: "1.0.0"
description: "Calculate minimum shots, complete kits and stranded pieces after cavity blocking."
description_zh: "按各零件封堵后的有效腔数测算最低模次、限产缺口与余件。"
---
# 多腔模具配套产量平衡

适用于同模同步生产多种零件时复核排产。仅作排产辅助工具，不作为最终审计或放行依据。
模次上限为拟议 / PENDING_POLICY_PARAM，由输入提供，无默认业务阈值。

## 使用示例

从仓库根目录运行，Python 3.10+，仅使用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

将下列内容保存为 UTF-8 的 input.json，可带 BOM。

```json
{
  "requested_kits": 10,
  "shot_limit": 7,
  "parts": [
    {"part_id": "壳体", "installed": 2, "blocked": 0, "pieces_per_kit": 1},
    {"part_id": "扣件", "installed": 4, "blocked": 1, "pieces_per_kit": 2}
  ]
}
```

示例各需 5、7 模，运行 7 模产出 14、21 件，可配 10 套，分别余 4、1 件，仅 WARNING，退出 0。
内置演示将上限改为 6 模，可配 9 套，缺 1 套，余 3、0 件，严格模式退出 2。

--demo 与 --input 路径二选一。--format 可选 json 或 md，默认 md。
--strict-exit 使 CRITICAL 返回 2，其余有效结果返回 0。未启用时有效结果均返回 0。
参数或输入无效时返回 1，错误写入标准错误。-h 或 --help 显示帮助。

## 输入约定

根对象和零件对象的字段均如示例，全部必填，拒绝重复键及未知字段。
计数可用 JSON 数字或十进制字符串，整数部分最多 64 位 ASCII 数字，可带前置负号和全零小数部分。
负零归零，拒绝负值、布尔值、指数、非有限数及空白。

|字段|约束与单位|
|---|---|
|requested_kits|正整数，目标套数|
|shot_limit|非负整数，最多可运行模次|
|parts|非空零件对象数组|
|part_id|非空且区分大小写的唯一字符串，仅限 Unicode 字母、数字、下划线、点和短横线|
|installed|正整数，安装腔数|
|blocked|非负整数，封堵腔数，必须小于 installed|
|pieces_per_kit|正整数，每套所需件数|

## 计算与输出

JSON 根对象含 skill_id（489_tooling_cavity_balance）、policy（拟议 / PENDING_POLICY_PARAM）、
disclaimer（辅助工具声明）、requested_kits、shot_limit、parts、alerts 和下表所列根字段。
parts 按原序保留四个输入字段并增加下表零件字段。所有输出计数为不带小数点的十进制字符串。
使用 Decimal 和 ROUND_HALF_UP 规范化整数，整除和向上取整按下表精确执行。

|位置|字段|算法|
|---|---|---|
|零件|active|installed − blocked|
|零件|required_shots|目标套数 × 每套用量 ÷ 有效腔数，向上取整|
|根|minimum_shots|各零件所需模次最大值|
|根|capped_shots|最低模次与模次上限的较小值|
|零件|produced|实际计划模次 capped_shots × 有效腔数|
|根|complete_kits|各零件产量整除每套用量后的最小值，含超额整套|
|根|shortfall_kits|目标套数减可配套数，最低为零|
|根|surplus_kits|可配套数减目标套数，最低为零|
|零件|stranded|产量 − 可配套数 × 每套用量|

alerts 为对象数组，每项包含 level、code、message（中文说明），无提示时为空。
缺口提示排在余件提示之前。

|边界|结果|
|---|---|
|封堵等于或超过安装腔数|无有效产能，拒绝输入|
|上限低于最低模次（含零）|运行至上限，CRITICAL / KIT_SHORTFALL|
|上限等于或高于最低模次|运行至最低模次，无缺口|
|任一零件余件大于零|WARNING / STRANDED_PIECES，仅报一次|
|全部余件为零|无余件提示，超额整套本身不触发告警|

假设每个有效腔每模产出一件合格品，封堵状态固定。未计库存、报废、换模或节拍变化。

## 资源索引

- engine.py 提供命令行、计算和中文报告。
- test_engine.py 覆盖输入、边界、示例和退出码。
