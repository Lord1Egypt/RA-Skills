# 语音识别

POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/audio

- multipart/form-data 的 `file`（WAV/MP3/M4A/AAC/OGG/FLAC/PCM/WebM），或 JSON 的 `pcm_base64`（兼容 `audio_base64`）；二者恰好其一，最大 5 MB。PCM 为单声道 16-bit little-endian，不带 Data URL 前缀。
- `language` 必填：mw/mn/zh/en。`sample_rate` 可选：8000/16000/48000，默认 16000。
- 成功只提取 `data.text`。

停止录音不会提交识别；用户确认开始识别后才发送。要翻译时另用新幂等键调用 /translation。

## 长音频异步

POST /api/v1/mongolian-ai/audio/async，输入同上，音频须短于 328 秒，平台分片处理并只结算一次。每 3 秒 GET /api/v1/mongolian-ai/audio/async/{id}，`completed`/`failed` 后停止；completed 时读取 `result.text`。`reconciliation_required` 为 true 时保留任务 ID 等待核对，不重新提交。
