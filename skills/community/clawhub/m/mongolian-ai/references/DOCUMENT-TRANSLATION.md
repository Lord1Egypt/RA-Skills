# 文档翻译

POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/word/translation
POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/pdf/translation

multipart/form-data：

- `file`：恰好一个，Word 仅 DOCX（不支持 DOC），PDF 仅 PDF，最大 5 MB。
- `from`/`to` 必填：zh、mw、mn 且不同。
- `mode` 可选：`all_text`（默认）或 `mongolian_only`（仅蒙古文）。

PDF 默认开启版式 OCR（含扫描件），按阅读顺序提取文字层与图片文字。可选 `include_layout_ocr`（传 `1` 或 `0`，不要传 `true`/`false`）、`layout_max_pages`（1–200，默认 30）、`layout_max_image_ocr`（1–60，默认 20）、`layout_dpi`（72–200，默认 110）、`ocr_language`（mw/mn/zh，默认 mw）。

成功只提取 `data.text`（译文文字），不生成可下载的 DOCX/PDF，也不保证原排版。失败时不得伪造译文；保存首次结果，重放不含正文。较大的文档可用异步路径，见 HTTP-REQUESTS。
