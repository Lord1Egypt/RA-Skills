# liber-speechapi 技能使用说明

`liber-speechapi` 直连 Liber Speech 服务（默认 `http://127.0.0.1:5555`），提供高级 TTS / ASR / VC 与运维探测。

**后端仓库**：https://github.com/liberalchang/Liber_SpeechAPI  
**维护镜像仓**：https://github.com/liberalchang/liber_openclaw （子模块路径 `Liber_SpeechAPI/`）

## 与 OpenClaw 语音插件的分工

- **日常听写 / 上传转写 / `/tts` 朗读 / 频道自动语音条 / Talk**：走 OpenClaw 语音提供商插件（`liber-speech`），不要用本 Skill 劫持。
- **本 Skill**：`health` / `models` / `help` 诊断、批量字幕（`srt`/`vtt`）、精细采样参数、**VC 换音**、非插件环境兜底脚本。

## 能力

- TTS：Chatterbox 11 个模型包，支持语速、语气强度、节奏等 v2 参数；格式仅 `wav` / `ogg_opus`
- ASR：`faster-whisper`（`large-v3` / `large-v3-turbo`）与 `Qwen3-ASR`；支持词级时间戳、VAD、热词
- VC：Chatterbox VC、Seed-VC；支持分段、seed、diffusion steps
- API：优先 `/api/v2` JSON，旧服务自动回退 `/api/v1`

## 前置条件

- 语音服务已在本机或可达主机运行，默认端口 `5555`（例如 `http://127.0.0.1:5555`）
- Python 3.10+
- `pip install -r requirements.txt`（仅依赖 `requests`）

## 配置

优先级：

1. CLI 覆盖（`--base-url` / `--api-key` / `--api-version`）
2. 环境变量 `LIBER_API_BASE_URL`、`LIBER_API_KEY`、`LIBER_API_VERSION`
3. `~/.openclaw/.env`
4. 技能目录 `.env`
5. 当前工作目录 `.env`

`LIBER_API_BASE_URL` 推荐写裸 origin：

- `http://127.0.0.1:5555`
- 仍兼容 `.../api/v1` 与 `.../api/v2`

可选 `LIBER_API_VERSION=auto|v1|v2`，默认 `auto`。

详细参数放在 `speechapi_config.json`（或 `~/.openclaw/workspace/config/speechapi_config.json`）的 `asr`、`tts`、`vc`、`global` 段；每段支持 `options` 对象。旧版无 `vc`/`options` 或含废弃 `insanely-fast-whisper` 字段的配置可兼容加载。

`.env` 仅保留占位符，不要提交真实密钥。

## 使用示例

```bash
# 健康检查 / 模型 / 参数帮助
python scripts/liber_speech_client.py health --base-url http://127.0.0.1:5555
python scripts/liber_speech_client.py models --base-url http://127.0.0.1:5555
python scripts/liber_speech_client.py help tts multilingual_v3 --base-url http://127.0.0.1:5555

# TTS（ogg_opus 本地保存为 .ogg）
python scripts/liber_speech_client.py tts "测试语音合成" --language zh --format ogg_opus --base-url http://127.0.0.1:5555

# ASR
python scripts/liber_speech_client.py asr audio.ogg --language zh --base-url http://127.0.0.1:5555
python scripts/liber_speech_client.py asr audio.wav --timestamps word --vad-filter --output srt

# VC（需 v2）
python scripts/liber_speech_client.py vc source.wav --prompt ref.wav --model seed-vc --convert-all
```

## 常用选项

所有子命令支持：

- `--base-url` / `--api-key`：本次调用覆盖配置
- `--api-version v1|v2|auto`
- `--timeout`：默认 120 秒；TTS/ASR/VC 默认 600 秒
- `--retries`：只重试连接错误、超时和 HTTP 5xx

退出码：

| 退出码 | 含义 |
|---|---|
| `0` | 成功 |
| `2` | 配置、参数或输入文件错误 |
| `3` | 网络或服务不可达 |
| `4` | 服务返回 API 错误 |

## 安全

- 音频下载对绝对 URL 做同源校验；跨源默认拒绝，避免 `Authorization` 泄露。
- 错误消息会脱敏，不回显 API key。

## 和 `liberastra` skill 的区别

- 本 skill 直连语音服务 `:5555` 的 `/api/v2`（回退 `/api/v1`），同步返回结果。
- `liberastra` skill 调用主平台 `:8000`，生成走异步任务。
- 两者不要混用 `LIBER_API_BASE_URL` 和 `LIBERASTRA_SERVER`。

## 变更说明（1.2.0）

- 定位收敛：日常听写/朗读归 OpenClaw 语音插件；本 Skill 负责诊断、批量字幕、精细参数与 VC。
- API：`auto` 探测 v2（含 401 视为 v2 存在），失败回退 v1；采纳 `split_api_base`。
- 修复：v1 克隆字段 `prompt`（非 `audio_prompt`）；`ogg_opus` 本地后缀 `.ogg`；替换过时 `insanely-fast-whisper` 参数与文档。
- 安全：绝对 `audio_url` 跨源拒绝下载，避免 Authorization 泄露；错误消息脱敏；空密钥可不发鉴权头。
- 对齐 11 TTS / 3 ASR / 2 VC；旧 `speechapi_config.json` 兼容加载；新增 `tests/test_client.py`。
