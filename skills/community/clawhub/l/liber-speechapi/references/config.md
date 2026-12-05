# Configuration

## `.env`

| Variable | Description |
|---|---|
| `LIBER_API_BASE_URL` | `http://host:5555`, `.../api/v1`, or `.../api/v2` |
| `LIBER_API_KEY` | Bearer token; same as server `LIBER_SPEECH_API_KEY`（可留空） |
| `LIBER_API_VERSION` | optional `auto` / `v1` / `v2` |

```env
LIBER_API_BASE_URL=http://127.0.0.1:5555
LIBER_API_KEY=your_api_key_here
LIBER_API_VERSION=auto
```

The client strips `/api/v1` or `/api/v2` to obtain the origin, then uses that origin for both versions.

加载优先级：CLI > 进程环境变量 > `~/.openclaw/.env` > skill 目录 `.env`。

不读取当前工作目录的 `.env`。从 `.env` 文件只复制 `LIBER_API_BASE_URL`、`LIBER_API_KEY`、`LIBER_API_VERSION`，其它键不进入进程环境。

## `speechapi_config.json`

生效路径：优先 `~/.openclaw/workspace/config/speechapi_config.json`，其次 skill 目录 `speechapi_config.json` / `config.json`。

```json
{
  "asr": {
    "language": "default",
    "task": "transcribe",
    "model": "default",
    "options": {}
  },
  "tts": {
    "model": "multilingual_v3",
    "language": "default",
    "format": "wav",
    "audio_prompt_path": "default",
    "options": {}
  },
  "vc": {
    "model": "seed-vc",
    "convert_all": true,
    "options": {}
  },
  "global": {
    "voice_summary_limit": 100,
    "default_clone_audio": "tmp/clone.wav",
    "telegram_tts_format": "ogg_opus",
    "asr_output": "json",
    "api_version": "auto"
  }
}
```

### `options`

`options` is flattened into the v2 JSON request. Examples:

```json
{
  "tts": {
    "options": {
      "speed": 0.9,
      "exaggeration": 0.7,
      "cfg_weight": 0.3
    }
  },
  "asr": {
    "options": {
      "timestamps": "word",
      "vad_filter": true,
      "initial_prompt": "LiberAstra、Chatterbox"
    }
  },
  "vc": {
    "options": {
      "seed": 42,
      "diffusion_steps": 20,
      "denoise": true
    }
  }
}
```

CLI `--params '{"...":...}'` has the highest priority.

### Default values

- `"default"` or `null` → omit the field and use the server default.
- `language` 使用 `"default"` 时不传该字段，不锁定中文。需要指定语言时写成 `zh`、`en`、`ja` 等代码，或在命令行用 `--language`。
- Missing key → use the client default config.
- Explicit `false` / `0` are kept.

### 旧配置迁移

旧版 `speechapi_config.json`（无 `vc`、无 `options`、含 `insanely-fast-whisper` 字段）仍可加载：

| 旧字段 | 行为 |
|---|---|
| `asr.batch_size` / `flash` / `hf_token` / `diarization_model` / `num_*_speakers` / `transcript_path` = `"default"` | 静默丢弃 |
| 上述字段为非 `"default"` | 告警并忽略。`hf_token` 等密钥字段只写 `<redacted>`，不回显原值 |
| `asr.model=openai/whisper-large-v3` | 规范化为 `large-v3` |
| `asr.timestamps=chunk` | 规范化为 `segment` |
| `tts.model=multilingual` | 规范化为 `multilingual_v3` |
| 旧 TTS 顶层采样（`exaggeration` 等）非 default | 迁入 `tts.options` 并告警 |
| 缺少 `vc` / `options` / `global.api_version` | 使用客户端默认值补齐 |

## Priority

1. CLI arguments (`--base-url`, `--api-key`, `--api-version`, `--params`, parameter flags)
2. `speechapi_config.json`
3. server defaults

`.env` only provides origin、API key 与可选 API version; it does not participate in sampling-parameter precedence.

## Version selection

- Base URL ending in `/api/v2` → v2
- Base URL ending in `/api/v1` → v1
- Bare origin → probe `/api/v2/help`; fallback v1
- `--api-version` / `LIBER_API_VERSION` overrides detection

v2-only parameters on a v1 server raise a configuration error.

## Quick start

```bash
python scripts/liber_speech_client.py health --base-url http://127.0.0.1:5555
python scripts/liber_speech_client.py help tts multilingual_v3 --base-url http://127.0.0.1:5555
python scripts/liber_speech_client.py tts "你好，欢迎使用" --speed 0.9
python scripts/liber_speech_client.py asr demo.wav --timestamps word
python scripts/liber_speech_client.py vc demo.wav --prompt ref.wav --convert-all
```
