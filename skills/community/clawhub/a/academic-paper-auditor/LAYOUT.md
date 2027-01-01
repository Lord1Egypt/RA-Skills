# 版面检查 · Layout review 2.2.0

适用 10.8、10.9。可直接目检，也可用随包提供的 layout.py 辅助检查。无需上传。仅对可信本地文件使用隔离环境，勿运行文档内的代码，勿跟随内嵌链接。

## 检查顺序 / Workflow

1. 分开标注 Word 源稿、同版导出 PDF、投稿系统合并 PDF。确认文件对应同一修订版。只有 DOCX 时，检查表格的显式分行、首行重复和行内分页设置。若已有可信的本地渲染能力，可在禁用宏和外部资源的隔离环境导出副本。优先使用作者提交的最终 PDF。缺少渲染结果时实际页数和自动换行待核实。
2. 核对物理总页数、正文、文献、附录和共页。正文分区含开头页。标题自动识别可能受目录、页眉、无编号分区影响。共页在多个分区出现，总页数只计一次。没有独立标题的分区不能判为零。扫描页、无文字页以及自动识别失败的表格须目检。
3. 对照每页渲染结果。单字落行或窄列先检查是否有意竖排、分类代码或计量单位。调整列宽或内边距，避免整体压小字号。续表核对表头、断行和孤行。查看题注与图表位置、末页留白、页底标题及相邻页面。报告应使用实际表号；无法对应时明确写“该页第几张表”。合并单元格可能影响行列序号。
4. 未指定期刊按 SKILL.md 询问一次，无明确答复则跳过期刊限额。整份计页才传入 --limit。排除文献、图表或补充材料时，按期刊原文和实际页码另算。即使没有上限也指出可压缩的具体页面，避免承诺编辑决定。

## Local commands / 本地使用

Python 3.10+ with pdfplumber for PDFs and lxml for DOCX. Tested with pdfplumber 0.11.9 and lxml 6.1.1. No network calls. If packages or execution are unavailable, use visual review and mark unavailable evidence. Test-only dependencies for test_layout.py are reportlab and python-docx. Use absolute paths in place of example filenames.

```sh
python -I layout.py paper.pdf
python -I layout.py paper.docx --pdf paper.pdf
python -I layout.py paper.docx --pdf paper.pdf --merged proof.pdf --limit 30 --target merged
```

The last example assumes a verified 30-page limit on the entire merged PDF. The default target is the entire main file including references and appendices. Never assume a page cap. No journal specified after one question means skip the journal rule. Do not infer acceptance or rejection.

Read the JSON locally. source is the supplied file, rendered its matching PDF, merged the submission proof. DOCX structure cannot establish actual page breaks. Check the final export visually, including adjacent pages. Findings are candidates, not confirmed faults. A null section is unverified. Section ranges use standalone English or Chinese headings and can overlap. Do not sum them. Page, grid, row and column numbers start at 1. File limits are 80 MiB, 500 PDF pages and 32 MiB for document.xml. For unsupported files use a trusted conversion or inspect manually.

| Signal | What to verify |
|---|---|
| single_tail / stacked | Stranded Chinese character or narrow column. Exclude intended vertical text. |
| row_split / repeat_header | Word flags or aligned grids across pages. Confirm actual split rows and missing headers. |
| wide / grid | Near-edge grid or unreliable table detection. Check borderless and merged cells visually. |
| orphan_heading / caption | Last heading near page foot, or edge caption without a detected object. Vector art may be missed. |
| space / no_text | Large lower gap or no extractable text. Check scans, graphics and intentional section breaks. |
| limit | Compare physical pages against the supplied whole-file rule. |

Report each confirmed problem with file, physical page, printed label, cell where applicable, proposed fix and recheck result. Include the pages visually reviewed. Do not infer a clean layout from an empty list.
