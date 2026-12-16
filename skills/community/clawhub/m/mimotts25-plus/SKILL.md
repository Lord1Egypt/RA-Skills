---
name: mimotts25-plus
description: Use when synthesizing speech with Xiaomi MiMo TTS 2.5 (mimo-v2.5-tts), designing custom voices from text descriptions, cloning voices from authorized audio samples, or directing expressive bilingual speech (小米 MiMo TTS 2.5 语音合成/音色设计/声音克隆/实时流式).
allowed-tools: Bash(python3 scripts/*)
metadata:
  openclaw:
    requires:
      env:
        - MIMO_API_KEY
      bins:
        - python3
    primaryEnv: MIMO_API_KEY
    emoji: "🎙️"
  compat:
    official: "XiaomiMiMo/MiMo-Skills"
    scripts:
      - mimo_tts.py
      - mimo_tts_voicedesign.py
      - mimo_tts_voiceclone.py
      - tts.py
---

# MiMo TTS 2.5 Plus

> **核心原则：** 情感/语气指令放 `user` 消息（`--context`），要朗读的文字放 `assistant` 消息（`--text`）。模型具备富文本理解能力，标点与语境本身即可触发自然停顿；搭配具体的 `--context` 画面描述可进一步提升表现力。

## 安全与隐私边界

- **仅限官方 HTTPS 端点**：所有脚本强制使用 HTTPS 且内置小米 MiMo 官方白名单（`api.xiaomimimo.com` / `token-plan-cn.xiaomimimo.com`），拒绝非官方域名、`http://` 与跨源重定向，防止密钥与音频外泄。
- **云端传输告知**：文本、风格指令及声音克隆样本会发送至小米 MiMo 云端 API，请勿提交未授权或高度机密的内容。
- **声音克隆合规授权**：声纹属于敏感生物特征数据。使用 `mimo_tts_voiceclone.py` 或 `tts.py --clone` 前，**必须确认音频样本为本人录制或已获权利人明确书面授权**，且不含无关对话或敏感背景音。脚本会校验合法 MP3/WAV 文件头魔数及 Base64 ≤ 10 MB 限制。
- **最小权限范围**：仅读取 `MIMO_API_KEY`（必需）及可选 `MIMO_API_BASE`（须在官方白名单内）/ `MIMO_OUTPUT`；仅读取指定的 MP3/WAV 样本文件；仅写入 `.mp3`/`.wav`/`.pcm` 音频输出路径。

## 风格与情感指令（`--context`）

- **支持中英文自由选择**：`--context` 与 `--text` 均支持中文或英文，按用户语言及目标音色选用即可（不强制特定语言）。
- **推荐提供 `--context`**：补全「情绪底色 + 语速节奏 + 声音质感」（至少两项），长文本可写明情绪转场（如 `播报 → 低语 → 嘶吼`）或复合情绪（如 `带着哽咽的笑意`）。
- **行内标签克制使用**：日常口播/通知优先用 `--context` + 正常标点（如 `……`、逗号）控制节奏与笑意，**不要硬塞拟声标签**；`（轻笑）`/`[叹气]` 等仅在需要明显拟声表演时使用，且避免紧跟在“哈喽/你好”等短开场词正后方（易触发突兀气声或重吸气）。
- **口播文本易读化**：将连写英文 slug 或技术缩写写成自然读法（如 `mimotts25-plus` → `MiMo TTS 2.5 Plus`），避免念歪。

```bash
# 中文示例（预置音色 + 实时低延迟流式输出为 WAV）
python3 scripts/mimo_tts.py \
  --text "（温柔）晚安……今天辛苦了，好好休息。" \
  --voice "冰糖" \
  --context "深夜安慰，像在耳边轻声说话，语速很慢，声音轻柔绵软" \
  --stream --output goodnight.wav

# English example (preset voice)
python3 scripts/mimo_tts.py \
  --text "Good morning! Ready to kick off the day?" \
  --voice "Chloe" \
  --context "Warm, upbeat morning greeting, light conversational pace, gentle smile in voice"
```

## 环境变量与集群选择

| 变量 | 说明 | 必需 |
|---|---|---|
| `MIMO_API_KEY` | 小米 MiMo 开放平台 API 密钥 | 是 |
| `MIMO_API_BASE` | 官方 HTTPS 端点白名单二选一（默认 `https://api.xiaomimimo.com/v1`） | 可选 |
| `MIMO_OUTPUT` | 默认输出音频路径（扩展名仅限 `.mp3`/`.wav`/`.pcm`） | 可选 |

允许的官方 HTTPS 集群：官方通用 `global`（`https://api.xiaomimimo.com/v1`，**默认**，适配 `platform.xiaomimimo.com` 密钥）、国内 Token Plan 集群 `cn`（`https://token-plan-cn.xiaomimimo.com/v1`）。可通过 `MIMO_API_BASE` 或 `--region global|cn` 切换。

## 模型与脚本

| 模型 | 脚本 | 用途与特性 |
|---|---|---|
| `mimo-v2.5-tts` | `scripts/mimo_tts.py` | 预置音色（支持唱歌、支持 `--stream` 低延迟实时流式） |
| `mimo-v2.5-tts-voicedesign` | `scripts/mimo_tts_voicedesign.py` | 文本描述定制音色（支持 `--optimize-text-preview` 自动润色/生成试听文案） |
| `mimo-v2.5-tts-voiceclone` | `scripts/mimo_tts_voiceclone.py` | 授权音频样本零样本复刻音色（mp3/wav，Base64 ≤ 10 MB） |
| 统一入口 | `scripts/tts.py` | 快捷入口（`--design` / `--clone` / `--context` / `--stream` / `--optimize-text-preview` / `--region`） |

音频格式：`--format` 支持 `mp3`（默认）、`wav`、`pcm`、`pcm16`（不支持 `ogg`）。完整参数请运行各脚本 `--help`。

```bash
# 预置音色（--voice 可省略，默认 mimo_default）
python3 scripts/mimo_tts.py --text "你好" --voice "冰糖" --context "温柔，语速稍慢"
# 声音设计（支持 --optimize-text-preview，此时可省略 --text 由模型自动生成贴合音色的文案）
python3 scripts/mimo_tts_voicedesign.py --context "25岁活泼女声，语速轻快，正在分享好消息" --optimize-text-preview
# 声音克隆（仅限本人或已获明确授权的 mp3/wav 样本）
python3 scripts/mimo_tts_voiceclone.py --voice-file sample.mp3 --text "你好" --context "自然亲切"
# 统一入口（--context 与 --user-msg 同义，--region global|cn）
python3 scripts/tts.py "你好" -v 冰糖 --context "轻松友好"
python3 scripts/tts.py --design "低沉磁性的深夜电台男主播，语速舒缓" --optimize-text-preview -o radio.mp3
python3 scripts/tts.py "你好" --clone sample.mp3 --context "沉稳自然"
```

## 预置音色与音频标签速查

- **预置音色**：`mimo_default`（默认，中国集群为冰糖/其他为 Mia）、中文女 `冰糖` / `茉莉`、中文男 `苏打` / `白桦`、英文女 `Mia` / `Chloe`、英文男 `Milo` / `Dean`。
- **整体风格**（放文本开头 `(风格)` / `（风格）` / `[风格]`）：`开心` `悲伤` `愤怒` `温柔` `慵懒` `磁性` `高冷` `活泼` `东北话` `四川话` `粤语` `夹子音` `御姐音` `正太音`；**唱歌模式仅限 `mimo-v2.5-tts`**，须把 `(唱歌)` / `(sing)` / `(singing)` 放在最开头。
- **行内细粒度标签**（仅戏剧化/拟声场景按需添加，支持 `(...)` / `（...）` / `[...]`）：`（小声）` `（沉默片刻）` `（深呼吸）` `（长叹一口气）` `（笑）` `（苦笑）` `（哽咽）` `（颤抖）` / `[pause]` `[sighs]` `[crying]` `[trembling]` `[clears throat]`。
- **导演模式 / 音色描述**：导演模式按「角色 + 场景 + 指导」三层写进 `--context`；Voicedesign 按「性别年龄 + 声音质感 + 情绪底色 + 语速节奏」写 1–4 句，避免矛盾词、后期效果词（混响/EQ）与模糊词。
- 完整官方 API 参数、全量标签表与示例见 [references/official-api-docs.md](references/official-api-docs.md)（参考官方教程：[mimo.xiaomi.com/mimo-v2-5-tts](https://mimo.xiaomi.com/mimo-v2-5-tts)）。

## 交付与配置

- 生成音频后返回：`MEDIA:output.mp3`（或实际输出路径）
- 获取密钥：[小米 MiMo 开放平台](https://platform.xiaomimimo.com/)
- 配置密钥：`export MIMO_API_KEY="your-key"` 或 `openclaw config set skills.entries.mimotts25-plus.apiKey "your-key"`
