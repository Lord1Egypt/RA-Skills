# HTTP 请求示例

所有请求使用 HTTPS 与 `Authorization: Bearer`；付费 POST 另带 `Idempotency-Key`：新操作用新 ID，重试原请求保留原 ID。`${AI_SKILLS_API_KEY:?}` 在未配置 Key 时直接报错，不发送空凭证。不要在日志中打印密钥或正文。

```sh
API=https://ai-skills.open-idea.net/api/v1/mongolian-ai

# 文本翻译（-D 保存响应头，用于读取计费信息）
curl -sS -D /tmp/mongolian-response-headers "$API/translation" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-translation-request-id" \
  -H "Content-Type: application/json" \
  --data '{"from":"zh","to":"mw","content":"你好"}'

# 对话
curl -sS "$API/chat/completions" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-chat-request-id" \
  -H "Content-Type: application/json" \
  --data '{"messages":[{"role":"system","content":"只用西里尔蒙古文回答。"},{"role":"user","content":"介绍蒙古文化"}]}'

# 文字转语音
curl -sS "$API/tts" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-tts-request-id" \
  -H "Content-Type: application/json" \
  --data '{"text":"ᠰᠠᠢᠨ ᠪᠠᠢᠨ᠎ᠠ","lang":"mw","voice":"Kore","speed":1,"sampleRate":16000}'

# 图片 OCR
curl -sS "$API/ocr" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-ocr-request-id" \
  -F "file=@/absolute/path/image.png" -F "language=mw"

# 语音识别
curl -sS "$API/audio" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-audio-request-id" \
  -F "file=@/absolute/path/recording.webm" -F "language=mw" -F "sample_rate=16000"

# Word / PDF 翻译
curl -sS "$API/word/translation" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-word-request-id" \
  -F "file=@/absolute/path/document.docx" -F "from=zh" -F "to=mn" -F "mode=all_text"

curl -sS "$API/pdf/translation" \
  -H "Authorization: Bearer ${AI_SKILLS_API_KEY:?}" \
  -H "Idempotency-Key: unique-pdf-request-id" \
  -F "file=@/absolute/path/document.pdf" -F "from=mn" -F "to=zh" -F "mode=mongolian_only"
```

multipart 请求不要手动设置 Content-Type。首次同步文件结果需在客户端保存，重放不含正文。

## 异步任务

适合较长文本、较大文档或网络不稳定的场景。提交返回 202 与任务 `id`，提交时预留余额，成功后只结算一次；轮询不重复执行或扣费。查询必须使用提交时的同一 Key。

| 提交 POST（前缀 `/api/v1/mongolian-ai/`） | 查询 GET | 终态 |
| --- | --- | --- |
| `translation/async`、`chat/completions/async`、`ocr/async`、`word/translation/async`、`pdf/translation/async`（输入同对应同步接口） | `{提交路径}/{id}` | `succeeded`（`result` 为同步接口的响应内容）、`failed`、`reconciliation_required` |
| `audio/async`（见 ASR）、`tts/async`（见 TTS） | `{提交路径}/{id}` | `completed`、`failed` |

- 每 3 秒轮询一次，到终态或等待上限即停止。
- 提交响应丢失时，先用原 `Idempotency-Key` 调用 `GET {提交路径}/by-key`（前五种）查询原任务；404 不代表提交已取消，不得换键重提。
- 结果保留 24 小时，过期后 `expired: true` 且不会自动重新执行。
- `reconciliation_required` 表示上游结果待核对：保留任务 ID 与预留余额，等待核对，禁止重新提交。同步结果未知时也不得改走异步重提。
