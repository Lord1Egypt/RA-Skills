---
name: cn-jiaofu-docx
description: This skill should be used when the user asks to build a print-quality Chinese teaching-aid (教辅资料) Word document for K-12 or exam-prep subjects — typically "做一个三角函数专题教辅 Word 版 / 把这份教研内容做成可直接印发的学员手册 / 出一份题库精讲教辅 docx". It produces a book-like A4 docx (cover, usage page, auto TOC, color-semantic callout boxes, fixed-width tables, page-headers/footers, back cover) using python-docx + Word COM field update, NOT by injecting markdown. Triggers on requests like "做成可用的教辅 Word", "学员手册版 docx", "Word 版专题讲义", "真题+讲解 教辅排版", "把这份内容做成真正能打印的教辅".
agent_created: true
---

# cn-jiaofu-docx — 高质感中文教辅 docx 生成

## When to use

Use this skill when the user wants a Chinese teaching-aid / student handbook in `.docx` that looks like a real, printable book — not a screenful of styled text. Typical signals:

- "做一份三角函数 / 数列 / 圆锥曲线的专题教辅"
- "把这份教研内容做成可直接印发的学员手册"
- "出一份题库精讲 docx"
- "Word 版讲义，要那种教辅书的版式"
- User previously complained the docx looked "版面太混乱" / "不够书感"

If the user just wants a quick plain Word file or a PPTX, do not use this skill — use `tencent-local-office-edit` or `tencent-pptx` instead.

## Why this exists

First-pass attempts at teaching-aid docx almost always go through one of these traps:

1. **Markdown → editor_sdk inject** → loses table structure, no merged cells, ASCII tree boxes, ugly `---` separators, no color semantics. User calls it "混乱".
2. **Markdown → python-docx direct convert** → Markdown has no concept of callout boxes, table zebra rows, page headers, auto TOC.

The reliable recipe documented here is **content-as-data + python-docx + Word COM field update**:

1. Compose content as structured Python calls (modules, callouts, tables, refs).
2. Render to docx with `scripts/jiaofu_lib.py` — handles fonts, colors, borders, shading, page setup, header/footer, TOC field.
3. Open the docx in Word COM, update TOC field, save — so the user opens the file and immediately sees the rendered TOC.

## Workflow

Follow these steps in order. Skip nothing.

### Step 1 — Plan structure before writing code

Decide:

- **Modules** (5–10 typical): what the chapter is about, in order.
- **Per-module content type**: heading + body prose / table / boxed list / "学生任务" callout / "教练验收" callout / "参考答案" callout.
- **Tables**: list columns, decide which column needs vertical merge (e.g., a "知识块" column in a 考情表).
- **Color semantics**: assign one of the 4 callout colors per content type. See `references/color-palette.md`.
- **Page count target**: A4, 16.3 cm content width, expect ~25 lines per page at 10.5pt 1.4 spacing.

### Step 2 — Copy the template builder

Copy `scripts/jiaofu_lib.py` next to your build script. Do **not** modify the library unless adding a new helper; treat it as the stable render layer.

### Step 3 — Write the build script

Pattern:

```python
from jiaofu_lib import (
    new_doc, cover, usage_page, toc_page, page_break,
    h1, h2, h3, body, li, bar_block, callout, make_table,
    add_module_break, model_box, problem_box, answer_box,
    set_core_props, SECTION_MARGINS, COLORS, FONTS,
)

doc = new_doc('专题特训营·教辅资料', '米赋教研中心')
set_core_props(doc, title='...', author='...')

# 封面
cover(doc, title='三 角 函 数', subtitle='图象 · 性质 · 恒等变换',
      tagline='专题辅导资料（学员手册）',
      info_lines=[('适用对象', '高三学生'), ('目标', '2027 年高考')],
      publisher='米赋教研中心', version='2026 年 9 月 · 第一版')

# 正文节（必须有）
sec = doc.add_section()
configure_section(sec)  # 边距、页眉、页脚
usage_page(doc, h1_text='使用说明', ...)
toc_page(doc)

# 模块 1
add_module_break(doc)
h1(doc, '模块 1　考情与趋势', tag='开营第一课：先知道"敌人在哪"')
h2(doc, '1.1　五年考情大数据（2021—2025）')
body(doc, '数据来源：...')
make_table(doc, headers, rows, widths=[2.5, 3.9, 8.4, 1.5],
           align_center_cols=(3,), merges=[(0, 1, 0), (2, 8, 0), ...])
# 学生任务
callout(doc, ['任务说明...', '1. 子任务一：______', '2. 子任务二：______'],
        title='【学生任务 1】', kind='student_task')
```

### Step 4 — Render and save

```python
doc.save(OUT_PATH)
```

### Step 5 — Update TOC and PAGE fields via Word COM (mandatory)

The docx file now has a placeholder where the TOC will go. Update it so the user sees the rendered TOC immediately on open:

```powershell
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open($absolutePath)
$doc.Fields.Update() | Out-Null
if ($doc.TablesOfContents.Count -gt 0) { $doc.TablesOfContents.Item(1).Update() }
$doc.Save()
$doc.Close($false)
$word.Quit()
```

### Step 6 — Visual QA (do not skip)

Export PDF for visual review, never trust the docx until you've seen the pages:

```powershell
$doc.ExportAsFixedFormat($pdfPath, 17)  # wdExportFormatPDF
```

Then render pages to PNG with PyMuPDF and Read them as images. Check against `references/qa-checklist.md`. If a page overflows or a box breaks, adjust widths/lines and rebuild.

## Color semantics (the core idea)

Four callout colors each carry one pedagogical meaning. Never swap them:

| Color name | Hex (fill / border) | Use for |
|---|---|---|
| Student task (amber) | `FFF8E1` / `E8B84B` | "【学生任务 N】" boxes — student must do something |
| Coach check (green) | `E8F5E9` / `A9D8B5` | "教练验收标准" — coach-facing acceptance criteria |
| Reflection (blue-grey) | `F3F6FB` / `2E5B9F` left bar | "反思追问" / "五连问" — 楷体 block with left navy bar |
| Answer (grey) | `F2F2F2` / `BFBFBF` | "参考答案" — must be hidden under a separator until student attempts |

Plus a 5th light blue for in-text info / rules:

| Info (light blue) | `EEF3FA` / `8FAADC` | 原题 / 变式 / 题干 boxes, rule statements |

Full palette and font table: `references/color-palette.md`.

## Critical rendering rules

These break the doc if violated. State them up front:

1. **CJK fonts must set `w:eastAsia` explicitly** via `rFonts/@w:eastAsia`. Setting only `font.name` (Latin) leaves Chinese in the default SimSun fallback. Use the `set_run_font` helper which does both.
2. **Tables need `tblLayout type="fixed"`** + per-cell `w:tcW/@w:w` to actually lock column widths. Without this Word auto-fits and the table explodes on long content.
3. **Cell margins via `tblCellMar`** in dxa (twips). Default is 0 and content hugs the border.
4. **Header row `w:tblHeader val="true"`** so the header repeats when the table breaks across pages.
5. **Vertical cell merge in tables** — pass `merges=[(row_start, row_end, col)]` to `make_table`. The library concatenates cell text; pass empty strings for non-first cells of the merge range, then the library removes empty paragraphs.
6. **First-line indent via `w:firstLineChars="200"`** (not `firstLine`) — Word treats `firstLineChars` as 2 character widths of the active font, which is the right semantic for Chinese body text.
7. **Always add a `spacer` paragraph after every table** — Word merges two adjacent tables if you don't.
8. **TOC field uses `\o "1-2"`** to include only H1 + H2; H3 (真题, 模型, 辨析) stays out of the TOC to keep it scannable.
9. **Restart page numbering at 1** in the second section via `pgNumType/@w:start="1"` — otherwise the cover counts as page 1 and the first content page is "page 2".

## Page setup defaults

```python
A4, portrait
margins: top 2.3 / bottom 2.0 / left 2.5 / right 2.2 cm
header_distance: 1.2 cm, footer_distance: 1.0 cm
content width: 16.3 cm  (used as the table-callout max width)
```

## Files

- `scripts/jiaofu_lib.py` — the render library. Import this; don't fork it.
- `references/color-palette.md` — full hex table and font table.
- `references/qa-checklist.md` — visual review checklist (read before declaring done).