# 视觉 QA 清单

每次生成教辅 docx 后，**必须**逐页检查以下项，才能交付。

## 自动检查（不依赖打开 Word）

- [ ] 文档段落数、表格数与计划一致（脚本末尾回读校验）
- [ ] Heading 1 / 2 / 3 的 outline level 正确，TOC 域能收集到
- [ ] 所有表格设置了 `tblLayout type="fixed"` 与逐格 `tcW`
- [ ] 所有 run 都走 `set_run_font`（eastAsia 已设）

## 视觉检查（必须渲染 PDF 逐页看）

1. **Word COM 导出 PDF**：
   ```powershell
   $word = New-Object -ComObject Word.Application
   $word.Visible = $false
   $doc = $word.Documents.Open($absolutePath)
   $doc.Fields.Update() | Out-Null
   if ($doc.TablesOfContents.Count -gt 0) { $doc.TablesOfContents.Item(1).Update() }
   $doc.Save()
   $doc.ExportAsFixedFormat($pdfPath, 17)  # wdExportFormatPDF
   $doc.Close($false); $word.Quit()
   ```

2. **PDF → PNG**：
   ```python
   import fitz, os
   doc = fitz.open(pdf_path)
   os.makedirs(out_dir, exist_ok=True)
   for i, page in enumerate(doc):
       page.get_pixmap(dpi=72).save(os.path.join(out_dir, f'p{i+1:02d}.png'))
   ```

3. **逐页检查**（用 Read 工具读 PNG）：
   - [ ] 封面居中无溢出
   - [ ] 使用说明页：教练蓝卡 + 学员琥珀卡 + 学习路线表对齐
   - [ ] 目录页：H1/H2 条目齐全，无占位符残留
   - [ ] 每个模块独立分页，模块大标题底部 navy 横线清晰
   - [ ] 学生任务琥珀 / 教练验收绿 / 反思追问蓝栏 / 参考答案灰 颜色语义一致
   - [ ] 表格表头 navy 白字、隔行浅蓝、列宽不溢出
   - [ ] 单元格竖向合并无残留空白段
   - [ ] 页脚"第 X 页"显示正确（封面页应为"第 1 页"或不被计算，看是否需要封面不计页）
   - [ ] 封底箴言居中

## 常见问题

| 现象 | 原因 | 修复 |
|---|---|---|
| 中文显示为非宋体 | `run.font.name` 没走 eastAsia | 改用 `set_run_font` |
| 表格列宽忽大忽小 | 没设 `tblLayout fixed` | 加 `fixed_layout(t)` |
| 两个表格紧贴合并 | 没插 spacer | 每张表后 `spacer(doc)` |
| 表格内合并后留空白行 | 合并时拼了被合并 cell 的空段 | 库已自动清；调用方无需处理 |
| TOC 打开是占位符 | 没跑 Word COM Update | 跑 `Fields.Update()` + `TablesOfContents.Item(1).Update()` |
| 页码从封面开始计 | 没设置 `pgNumType start=1` | 在正文节调 `configure_section` 时 `restart_page_numbering=True` |
| 表格内中文溢出 | 列宽总宽 > 16.3 cm | 重新分配 widths，总和 ≤ 16.3 |
| 反思追问视觉太轻 | 没有左竖栏或底色 | 确认走 `bar_block`，会同时加竖栏 + 底色 |