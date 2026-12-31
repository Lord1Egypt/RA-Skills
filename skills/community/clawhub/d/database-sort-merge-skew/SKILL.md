---
name: database-sort-merge-skew
display_name: "归并连接重复键爆量核算"
version: "1.0.0"
description: "Estimate inner and left join rows, bytes and the first cap crossing from sorted key runs."
description_zh: "按有序键频次核算内连接、左连接输出行数和字节量，定位首次超限键。"
---
# 归并连接重复键爆量核算

用于连接前容量估算、重复键倾斜排查。仅供辅助核算，不构成最终审计结论。
所有行数上限均为拟议 / PENDING_POLICY_PARAM。工具离线运行，不连接数据库。

## 使用示例

从仓库根目录运行，Python 3.10+，仅需标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

将以下内容保存为 UTF-8 的 input.json，演示使用相同数据。

```json
{
  "join_type": "left",
  "left_runs": [{"key":"A","count":2},{"key":"B","count":3},{"key":"C","count":80}],
  "right_runs": [{"key":"A","count":4},{"key":"C","count":50}],
  "left_nulls": 2,
  "right_nulls": 5,
  "row_bytes": 64,
  "row_cap": 1000
}
```

A 输出 8 行，B 补 3 行，C 增加 4000 行，累计 4011 行首次超限。
最后补左 NULL 2 行，共 4013 行、256832 字节。严格模式退出 2。

## 输入约定

根对象和每条记录必须恰好包含示例字段，禁止重复字段。

|字段|类型与边界|
|---|---|
|join_type|字符串 inner 或 left|
|left_runs、right_runs|可空数组，各侧按 key 严格升序，同键先汇总为一条记录|
|key|非空文本或十进制数，可为负数或小数，两侧统一类型，禁止 JSON null|
|count|正整数，表示该键在该侧的行数|
|left_nulls、right_nulls|非负整数，分别记录两侧空键行数|
|row_bytes|正整数，固定输出行宽，单位字节|
|row_cap|非负整数，累计输出行数上限，拟议 / PENDING_POLICY_PARAM|

数值接受 JSON 数字或数字字符串，均须完整匹配 ASCII 格式 `-?[0-9]+(?:\.[0-9]+)?`，
含符号和小数点最多 100 字符。JSON 数字还须符合 JSON 语法，数字字符串允许前导零。
整数字段允许全零小数部分。拒绝布尔值、指数形式和非有限数，负零归零。
数字形式的键按数值比较（如 `"02"` 和 `2` 相等）。

文本键禁止首尾空白、C0、DEL、C1 控制符、U+2028、U+2029 和孤立代理码位。
为防止非标准数字被当作文本键，另对文本的 Unicode NFKC 规范化副本做整串检查。
以下形式均拒绝，字母匹配忽略大小写。

- 可带符号的 `NaN`、`Inf`、`Infinity`。
- 可带符号的 Unicode 十进制数字串，可含一个小数点（`.` 或 U+066B，两侧至少一侧有数字），
  也可后接 `e`、可选符号和至少一位 Unicode 十进制数字。

上述符号包括 `+`、`-`、`−`、`➕`、`➖` 及其 NFKC 兼容形式。
例如 `"+１２"`、`"1e３"`、`"＋1"`、`"+1"`、`"1E+2"` 均为无效输入，退出 1。
合法文本保留原文，按 Unicode 码点比较，区分大小写。`"NULL"` 是普通文本键。

## 规则与边界

双游标跳过较小的右键，相等时输出左右频次之积。仅 left 保留未匹配左键原行数，
并在所有普通键之后追加左 NULL。右 NULL 从不参与匹配。超限后继续累计至结束。
输出字节为总行数乘行宽，Decimal 精确计算，整数输出采用 ROUND_HALF_UP。
不模拟数据库排序规则、压缩、页开销或真实执行计划。

|累计行数与上限|status|严格退出码|
|---|---|---|
|小于|OK|0|
|等于|OK|0|
|大于|CRITICAL|2|

--demo 与 --input 路径必选其一。--format 可选 json 或 md，默认 md。
未指定 --strict-exit 时有效输入均退出 0。参数或输入错误写入标准错误并退出 1。

## JSON 输出

根对象中除 first_crossing 外均为字符串，数值用无指数、无多余小数零的字符串表示。

|字段|含义|
|---|---|
|policy、disclaimer|拟议 / PENDING_POLICY_PARAM、辅助核算声明|
|join_type、left_nulls、right_nulls、row_bytes、row_cap|规范化输入参数|
|matched_rows|匹配乘积合计|
|unmatched_left_rows、null_rows|未匹配非空左键、左 NULL 各自贡献的输出行数，inner 均为零|
|output_rows、output_bytes|最终总行数、总字节|
|status|OK 或 CRITICAL|
|first_crossing|未超限为 null，否则为对象，含 key（字符串，左 NULL 组为 null）、added_rows（该组输出行数字符串）、cumulative_rows（该组结束时累计行数字符串）|

## 资源索引

- engine.py 提供命令行、校验、核算与报告。
- test_engine.py 在进程内覆盖边界、异常、文档示例和命令行退出码。
