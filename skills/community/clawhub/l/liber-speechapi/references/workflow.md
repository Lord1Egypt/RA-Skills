# Workflows

> **边界**：若已启用 OpenClaw 语音提供商插件（`liber-speech`），聊天框听写、上传转写、`/tts` 朗读、频道自动语音条与 Talk 由网关自动接管，**无需**手动触发 Mode 1。本 Skill 主要用于诊断、批量字幕、精细参数与 VC。

## Mode 1: Telegram/openclaw 语音工作流（非插件兜底）

仅在未安装语音插件、或需要脚本级兜底时使用：

1. Receive or download the Telegram voice/audio file.
2. Run ASR:
   - v2: upload the file, then `file_id`, optional `language`（用户自选，默认不传）, `task=transcribe`
   - extract `text`
3. Send the transcript to openclaw.
4. Generate the full textual reply.
5. Compress it for voice:
   - keep the direct answer and essential facts
   - remove markdown, code, tables, and repeated explanation
6. Run TTS:
   - `format=ogg_opus`（本地保存为 `.ogg`）
   - `model` from config；`language` 仅在用户或配置显式指定时传入
   - optional reference audio（v1 表单字段名为 `prompt`）
7. Return the audio URL or saved file to Telegram.

## Mode 2: Direct text-to-speech

Use when the user explicitly asks for advanced / scripted TTS（日常朗读优先走语音插件）。

- default format: `wav`
- default model: `multilingual_v3`
- use clone audio only when enabled and the file exists
- v2 advanced parameters are optional; omitted values use server defaults
- do not force summarization unless a short spoken version is requested

## Mode 3: Direct speech-to-text

Use when the user explicitly asks for batch / advanced ASR（含字幕导出）。

- default output: structured JSON
- plain text / `srt` / `vtt` when requested
- `timestamps=word` for word-level output
- use `vad_filter`, `initial_prompt`, and `hotwords` only for faster-whisper models
- Qwen3-ASR cannot translate or use VAD/beam/hotwords

## Mode 4: Voice conversion（VC 换音）

语音插件不做 VC；换音一律走本 Skill。

1. Validate source and reference files.
2. Choose `chatterbox` or `seed-vc`.
3. Choose either:
   - `convert_all=true` for the whole track
   - `segments=[{start,end}]` for selected ranges
4. Optional v2 parameters:
   - Seed-VC: `seed`, `diffusion_steps`, `inference_cfg_rate`, `n_quantizers`, `temperature`
   - common: `denoise`, `normalize_loudness`, `target_lufs`, `output_sample_rate`
5. Download `audio_url`（同源校验）and return the local path.
6. VC requires `/api/v2`; v1 servers are rejected with a clear error.

## v2 调用流（摘要）

1. `POST /api/v2/files` 上传输入 / 参考音频 → `file_id`
2. `POST /api/v2/{tts|asr|vc}/...` 带 JSON 参数
3. 下载相对或同源 `audio_url`

`auto` 模式下先探测 `/api/v2/help`；失败则回退 multipart `/api/v1`。

## Failure strategy

### ASR failure

- return plain error text
- ask the user to resend clearer audio if needed

### Summarization failure

- conservatively trim text to the configured limit

### TTS or VC failure

- return a plain text error or fall back to the original reply
- do not block the surrounding chatbot workflow

### Clone audio missing

- continue without cloning
