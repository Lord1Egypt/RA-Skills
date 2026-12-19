# 编辑计划 JSON 格式

`build_from_template.py --plan plan.json` 读取以下字段，全部可选，按出现顺序执行。

```json
{
  "cell_edits": [
    {"table": 0, "row": 0, "col": 1, "text": "半自动灌胶机"},
    {"table": 0, "row": 3, "col": 1, "text": ""},
    {"table": 1, "row": 1, "col": 4, "text": "张三", "para_index": -1},
    {"table": 0, "row": 2, "col": 0, "para_texts": ["Party A", "甲方"]}
  ],
  "paragraph_edits": [
    {"index": 42, "text": "买方同意采购……"},
    {"find": "示例项目号-旧设备名称各一套", "contains": true,
     "text": "新设备一套，含……"}
  ],
  "section_replace": {
    "start": 66,
    "end": 132,
    "donors": [
      {"donor_index": 66, "text": "半自动灌胶机技术要求："},
      {"table_donor_index": 20,
       "rows": [["参数项目", "参数值"], ["吐胶方式", "固定/手持"]],
       "widths": [3200, 6546],
       "header_col": 3, "body_col": 3},
      {"donor_index": 69, "text": "1.3主要配置："},
      {"table_donor_index": 1,
       "rows": [["序号", "名称", "备注"], ["01", "钣金机架", "定制"]],
       "widths": [600, 1800, 7346]}
    ]
  },
  "header_string_replacements": [["模板作者", "张三"]],
  "header_date_edits": [{"old": "2020-01-01", "new": "2026-01-01"}],
  "core_replacements": [["模板作者", "张三"]],
  "forbidden_strings": ["MODEL-XXXX-GJ", "旧设备名称", "示例项目号"],
  "required_strings": ["新设备", "张三", "2026-01-01"]
}
```

## 字段说明

| 字段 | 含义 |
|---|---|
| `cell_edits` | 表格单元格文字替换。`table` 是**表格序号**（`inspect_template.py` 输出的 `TABLE #n`，从 0），`row`/`col` 从 0。`para_index` 默认 -1（最后一个段落）。双语标签单元格（Buyer/买方 两段）用 `para_texts: ["Party A", "甲方"]` 按段落索引分别替换，否则会拼成 `BuyerParty A 甲方`。注意这与 `table_donor_index` 的 body 下标不是同一套编号。 |
| `paragraph_edits` | 段落文字替换。用 `index`（body 元素下标）或 `find`（精确/包含匹配）定位。 |
| `section_replace` | 删除 `[start, end)` 范围的 body 元素，在 start 位置按顺序插入 `donors`。段落 donor 用 `{donor_index, text}`；表格 donor 用 `{table_donor_index, rows, widths, ...}`，两者可混排。 |
| `header_string_replacements` | 页眉部件的简单字符串替换（不重新序列化，命名空间零风险）。 |
| `header_date_edits` | 页眉中被拆成多个 run 的日期值整段替换。 |
| `core_replacements` | `docProps/core.xml` 的字符串替换（作者、最后修改者等）。 |
| `forbidden_strings` | 校验用：所有 XML/rels 部件中均不得出现的字符串。 |
| `required_strings` | 校验用：任一 XML/rels 部件中出现即可；页眉日期写在 `header_date_edits` 时由 `header1.xml` 命中。 |

## 表格 donor 参数

`section_replace.donors` 里出现 `table_donor_index` 时按表格处理：

| 字段 | 含义 |
|---|---|
| `table_donor_index` | 模板 **body 元素下标**（`inspect_template.py` 行首的三位数字），不是 `TABLE #n` 序号。本模板修订记录表是 body 20 / `TABLE #1`。保留其 `tblPr`（边框/缩进）。 |
| `rows` | 二维数组，第 0 行是表头；每个内层数组的长度必须等于 `widths` 长度。 |
| `widths` | 每列宽度（twips），同时写入 `tblGrid/gridCol` 和每个 `tcW`；总和即表宽。 |
| `header_col` / `body_col` | 用供体表格哪一列作表头/正文单元格样式来源，从 0 计。默认取最后一列；6 列修订记录表通常指定 `3`（描述列，正文为 Arial 10pt、表头加粗居中）。 |
| `header_row` / `body_row` | 用供体表格哪一行作样式来源，默认 0 和 1。越界时自动取最后一行。 |

表格克隆后会自动删除所有 `w14:paraId` / `w14:textId`，每个单元格只保留第一个段落，
因此供体单元格若有英文+中文两段，最终只留下第一段（样式仍保留）。

## 如何取得 index / donor_index

先运行：
```bash
python3 scripts/inspect_template.py template.docx
```
输出形如：
```
002 P[31] draw=False :: Procurement Technical Agreement
015 TABLE #0 rows=5
      r0: Project Name / 项目名称 | 示例项目号-旧设备名称
066 P[] draw=False :: 旧设备名称技术要求：
069 P[ab] draw=False :: 1.1设备的详细技术要求描述：
070 P[ab] draw=False :: 本旧设备名称分向下锁和向上锁两组……
```
- 封面表即 `TABLE #0`，修订记录表通常是 `TABLE #1`，签署表 `#2`。
- 技术正文整段替换：start/end 取模板中该技术章节的起止段落下标。
- 样式供体选同类段落：加粗小节标题用 `1.1…` 段的下标；正文用普通正文段；
  缩进条款用带 `w:ind left` 的段下标。

## 常用商务条款保留原则
第 2 章（交货计划和验收）、第 3 章（售后服务）、第 4 章（协议签署）通常原样保留，
只在 signature 表填编写人/修订人。买方主体若无新信息，沿用模板原值。
