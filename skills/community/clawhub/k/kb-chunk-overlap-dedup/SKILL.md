---
name: kb-chunk-overlap-dedup
display_name: "知识库文档切片（Chunking）长度分布、重叠率、Token 预算与近重复碎片污染审计器"
version: "1.0.0"
description: "Audit chunk lengths, overlap, Markdown boundaries and duplicate content before embedding."
description_zh: "向量化前检查切片预算、来源缺失、跨片结构和重复模板。"
---
# 嵌入前切片审计

适用于切片策略调整、索引更新和模板清理。本辅助工具仅估算嵌入风险，不构成最终审计结论，请用目标模型复核。无需联网，不执行正文，不改写索引。

## 使用示例

在技能目录运行 Python 3.10+。将下方 JSON 保存为 case.json。

```json
{
  "config": {"min_tokens": 5, "context_limit": 10},
  "chunks": [
    {"chunk_id":"a","doc_id":"D","section":"序列","page":1,"text":"甲乙丙丁戊己庚辛壬癸"},
    {"chunk_id":"b","doc_id":"D","section":"序列","page":2,"text":"壬癸子丑寅卯辰巳午未"}
  ]
}
```

```console
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例文件合计 20 Token，重叠 2 字符，比例 0.200000，无预警。内置演示含超限。
`--demo` 与 `--input PATH` 必选其一。输入为 UTF-8 JSON，可带 BOM。
`--format json|md` 默认 md。成功返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARN 仍为 0。演示的两条命令依次返回 2、0。
参数或数据错误返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

## 输入约定

顶层对象必填 chunks，选填 config。各层拒绝未知字段和重复键。
chunks 为 1 至 1000 个对象，按文档阅读顺序排列，可交错。每条字段如下。

|字段|约束|
|---|---|
|chunk_id|必填字符串，去首尾空白后非空、全局唯一，仅允许 Unicode 字母数字、下划线、点、短横线|
|text|必填非空白字符串，须可编码为 UTF-8，单片最多 100000 码点，全批最多 1000000|
|doc_id / section|文档标识与章节，去首尾空白后须为可打印字符串|
|page|正整数，最多 1000000000，同文档已知页码不得递减|

字段值禁止 C0（U+0000–U+001F）、DEL（U+007F）和 C1（U+0080–U+009F）控制字符，唯一例外是 text 中的 LF 或 CRLF 换行。单独的 CR 和制表符均无效。
对 chunk_id、doc_id、section 先检查原串长度（最多 128 码点，含首尾空白）和控制字符，再用 Python 的 `str.strip()` 去掉首尾 Unicode 空白（含普通空格、全角空格 U+3000 和不换行空格 U+00A0），最后检查 `str.isprintable()`。内部空白不折叠，chunk_id 内部不允许空白。标识比较区分大小写。
doc_id、section、page 省略、为 null 或仅含允许的空白时分别报 MISSING_DOC_ID、MISSING_SECTION、MISSING_PAGE。无 doc_id 不参与相邻比较。
数值接受普通十进制数或数字字符串，整数部分最多 12 位，小数最多 6 位，整数项须无小数余量。拒绝布尔值、非有限值及指数写法（包括 JSON 数字和字符串），负零归零。

## 规则与边界

config 为可选对象。默认与自定义阈值均为**拟议 / PENDING_POLICY_PARAM**。

|字段|默认|合法范围与触发条件|
|---|---:|---|
|context_limit|512|1 至 1000000000 整数，超过报 OVER_LIMIT（唯一 CRITICAL）|
|min_tokens|16|1 至 context_limit 整数，低于报 MICRO|
|overlap_min|0.10|0 至 overlap_max，低于报 LOW_OVERLAP|
|overlap_max|0.25|overlap_min 至 1，高于报 HIGH_OVERLAP|
|shingle_size|5|1 至 64 整数，归一化字符窗口宽度|
|near_threshold|0.85|大于 0 且不超过 1，Jaccard 大于等于此值报 NEAR|

- 字符数按原始 Unicode 码点含空白。每段连续 ASCII 字母数字按长度除以 4 向上取整，其余非空白码点各计 1 Token。分位取升序第 ceil(片数 × 百分位 / 100) 项。总预算包含重复片。
- 同文档相邻两片取原文最长相同左片后缀与右片前缀，除以较短片长度。比较使用精确交叉乘积，展示用 ROUND_HALF_UP 保留六位小数。
- 结构扫描按文档保留状态，跳过已重叠前缀中整行内容已覆盖的行。右片完全被覆盖或仅为已覆盖的末行补上换行时，不报结构告警，末行状态传给下一对切片。重叠止于行内时，用右片该行的完整行首判断语法。若续写了上次的完整末行，从该行之前的状态重新解析。新增空行保留，空行会清除末行的标题或表格标记。
- 有新增行或行内续写时，按下表顺序每对至多报一项结构告警。围栏、表格和标题允许行首缩进 0 至 3 个空格。围栏内及行首 HTML 注释（去左侧空白后以 `<!--` 开始，至含 `-->` 的行结束）内不识别标题和表格。

|告警|边界条件|
|---|---|
|CODE_SPLIT|左片结束时围栏未闭合。起始标记为至少三个连续反引号或波浪线，反引号围栏的后缀不得含反引号。闭合行使用同一字符，长度至少等于起始标记，后面仅允许空格|
|TABLE_SPLIT|左片末行与右片首个未完全覆盖的行均为首尾带竖线的至少两列表格行，允许空单元格及行末空格。仅重叠行是表格、其后为正文，或两表之间有新增空行时不报|
|HEADING_SPLIT|左片末行为一至六个井号，后接空格及标题文字或仅有井号及可选空格|

- 全批按 NFKC、casefold、空白折叠并去首尾空白后计算 SHA-256，相同报 EXACT，关联首片。各组首片之间比较连续字符窗口集合，交集大小除以并集大小。短于窗口仅查精确重复。除超限外均为 WARN。
- 重叠可能来自偶然同字。结构规则仅启发式识别部分 Markdown，复杂嵌套、转义及片首缺失上下文可能误报或漏报。近重复按代表片两两比较，最坏比较次数随片数平方增长。候选须人工复核，不推断实际 Top-K 效果。

## JSON 输出

|顶层字段|内容|
|---|---|
|policy / disclaimer|阈值标记与辅助工具声明字符串|
|config|上述六项生效值，整数为 JSON 整数，比例为十进制字符串|
|chars / tokens|各为含 p10、p50、p90、max、total 的整数对象|
|chunks|数组，每项 chunk_id 字符串、chars 与 tokens 整数|
|adjacent|数组，每项 left_id、right_id 字符串、overlap_chars 整数、overlap_ratio 六位小数字符串|
|duplicates|数组，每项 kind（EXACT 或 NEAR）、left_id、right_id、similarity（六位小数字符串）|
|alerts|数组，每项 level（WARN 或 CRITICAL）、code、chunk_id、peer_id（关联切片字符串或 null）、message 中文说明|

JSON 中的切片标识保留去首尾空白后的值。Markdown 在切片明细、相邻重叠、重复候选和风险提示中均用行内代码显示切片标识，包括关联标识，以区分 `__A__` 和 `A` 等不同标识。
Markdown 报告在相邻重叠、重复候选、风险提示对应数组为空时，分别显示“无相邻切片。”、“无重复候选。”和“无预警。”。

## 资源索引

- `engine.py` 命令行、内置示例与报告
- `test_engine.py` 单元与命令行入口测试
- `SKILL.md` 参数与判定规则
