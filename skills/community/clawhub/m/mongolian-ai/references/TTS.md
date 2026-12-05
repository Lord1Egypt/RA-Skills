# 文字转语音

POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/tts（JSON）

- 必填 `text`（最多 600 字）与 `lang`：`mn-Cyrl`（西里尔蒙古文）、`mn-Mong`（传统蒙古文）、`zh-Hans`、`en`，兼容 `mn`、`mw`、`zh`。
- 可选 `voice`：Kore、Puck、Zephyr、Charon、Fenrir、Aoede、Leda、Orus、Iapetus、Sulafat、Achird、Achernar；`speed` 0.5–2；`sampleRate` 8000/16000/22050/44100/48000。
- 成功返回 `data.audio_base64` 与 `data.mime_type`，按 mime_type 解码保存为音频文件，不直接展示 Base64。
- 按合成字符计费。重放只返回 `source: tts`、`replayed: true`、`content_retained: false`，不再返回音频。

## 长文本异步

POST /api/v1/mongolian-ai/tts/async，字段同上，`text` 最多 3000 字。每 3 秒 GET /api/v1/mongolian-ai/tts/async/{id}，`completed`/`failed` 后停止。完成后用同一 Key 的 Authorization 下载 `result.audio_url`（非公开链接，24 小时后过期返回 410）；下载不会重复扣费。不要把 Key 放进 URL，也不要把音频 Base64 写入日志。
