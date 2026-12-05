# 图片 OCR

POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/ocr

- multipart/form-data 的 `file`，或 JSON 的 `image_base64`（不带 Data URL 前缀），二者恰好其一；解码后最大 5 MB。
- 格式：JPG/JPEG/PNG/BMP/WebP/TIFF；不接受图片 URL。
- `language` 可选：mw/mn/zh/en，默认 mn。
- 成功只提取 `data.text`。

只识别时直接展示原文；还要翻译时确认文字方向后再调用 /translation。保存首次结果，重放不含识别正文。
