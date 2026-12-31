---
name: db-btree-fanout
display_name: "数据库索引树层高测算"
version: "1.0.0"
description: "Estimate leaf capacity, internal fanout, page counts and height transitions for fixed-width indexes."
description_zh: "根据页布局、填充率与行数估算索引层高，识别叶页容量和内部扇出冲突。"
---
# 数据库索引树层高测算

适用于固定宽度索引设计、容量规划和扩容前方案对比。假设与填充参数均为拟议 / PENDING_POLICY_PARAM。
仅作容量规划辅助工具，不构成最终审计结论。

## 使用示例

在仓库根目录运行。将下方 JSON 作为输入文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一，`--format json|md` 默认 md。
输入或参数无效返回 1，错误写入 stderr。有效报告默认返回 0。
加 `--strict-exit` 后任一 CRITICAL 返回 2，正常或仅 WARNING 返回 0。
演示含常规、空表和超宽键方案，首条命令预期返回 2。

```json
{
  "scenarios": [
    {
      "id": "样例A",
      "page_bytes": 8192,
      "leaf_header_bytes": 128,
      "internal_header_bytes": 64,
      "fill_fraction": "0.9",
      "key_bytes": 16,
      "pointer_bytes": 8,
      "row_locator_bytes": 8,
      "row_count": 500000
    }
  ]
}
```

样例叶页可用 7257 字节，内部页可用 7315 字节，叶容量 302，扇出 305。
各层页数为 [1656, 6, 1]，层高 3。第 303、92111、28093551 行分别升至 2、3、4 层。

## 输入约定

UTF-8 JSON（可带 BOM），顶层仅含 scenarios 数组（1 至 100 项）。
上例各字段必填，禁止重复键及额外字段。

|字段|约束|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 位，限 ASCII 字母、数字、下划线、连字符及 U+4E00 至 U+9FFF 汉字|
|page_bytes|页大小，正整数字节|
|leaf_header_bytes / internal_header_bytes|叶页和内部页各自的页头字节数，非负整数且分别小于页大小|
|fill_fraction|共用填充比例，0 < f ≤ 1|
|key_bytes / pointer_bytes / row_locator_bytes|键、子页指针、行定位符各自的大小，正整数字节|
|row_count|非负整数行数|

数值支持 JSON 数字或十进制字符串（可带负号，整数部分及可选小数部分各 1 至 40 位 ASCII 数字）。
拒绝科学计数法、非有限值、布尔值、控制字符及字符串内空白。整数允许零小数尾数，负零按零处理。

## 规则与边界

分别取 U = floor((页大小 − 对应页头) × f)，记叶页和内部页可用量为 L、I。
键、指针、定位符大小记为 K、P、R。叶容量 C = floor(L / (K + R))。
内部页预留首指针，I < P 时扇出 F = 0，否则 F = 1 + floor((I − P) / (K + P))。

|条件|处理|
|---|---|
|L < K + R|CRITICAL / EMPTY_LEAF|
|I < K + 2P|CRITICAL / LOW_FANOUT，可与上一项同时触发|
|L = K + R，I = K + 2P|容量 1、扇出 2，结构可用|
|结构可用且行数为 0|WARNING / NO_ROWS，未分配页，层高 0，第 1 行进入第 1 层|
|0 < 行数 ≤ C|根即叶，层高 1|
|行数 > C|叶页数向上取整为 ceil(行数 / C)，每次取 ceil(下层页数 / F)，直到单根|

层高 h ≥ 1 最多容纳 C × F^(h−1) 行，再加一行升层。
Decimal 精度 128，输出整数尺度采用 ROUND_HALF_UP，容量向下、页数向上取整优先，不提前舍入填充率。

## JSON 输出

顶层 title（标题）、policy（参数状态）、disclaimer（辅助声明）为字符串，
critical 为是否存在严重冲突的布尔值，results 按输入顺序列出方案。

|方案字段|含义|
|---|---|
|id / row_count|字符串标识、整数行数|
|leaf_usable_bytes / internal_usable_bytes|叶页、内部页可用整数字节|
|leaf_capacity / fanout|每叶行数、每内部页子页数，均为整数|
|height / pages_by_level|整数层高、从叶至根的整数页数数组，空表数组为空|
|transitions|对象数组，height 为目标层高，first_row 为达到该高度的首行号，均为整数。非空时从第 2 层列至下一次升层|
|alerts|对象数组，level 为 WARNING 或 CRITICAL，code 为上表代码，message 为中文说明，无告警为空数组|

严重冲突时 height 为 null，pages_by_level 和 transitions 为空数组。
模型假设每行一条叶记录、内部键等宽，各层统一填充，不模拟压缩、页分裂历史、缓存或实测性能。

## 资源索引

- `engine.py` 提供命令行、脱敏演示和报告。
- `test_engine.py` 提供标准库单元测试与命令行验证。
