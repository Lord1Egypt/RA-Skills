---
name: audio-generation
description: AI 音频生成与转写：语音合成（TTS）、音效生成（SFX）、语音转文字（STT），云 API/免费/本地三路线选型与交付规格
source:
  type: derived
  repo: elevenlabs/skills
  path: text-to-speech/SKILL.md
  version: 1.0.0
  updated: 2026-11-02
  url: https://skills.sh/elevenlabs/skills/text-to-speech
metadata:
  category: 音频生成
  platform: 通用
  difficulty: 进阶
tags:
  - audio-generation
  - tts
  - text-to-speech
  - speech-to-text
  - sound-effects
  - transcription
---

# Audio Generation — AI 音频生成与转写

> 把 AI 变成音频产线：语音合成、音效生成、语音转写三条路线，选对模型与工具、控住参数，产出可直接交付的音频素材。基于 ElevenLabs 官方技能（text-to-speech 18.3K / speech-to-text 12.9K / sound-effects 12.8K 安装）改编，并整合 edge-tts 免费路线（aahl/skills@edge-tts，8.5K 安装），按成本与合规约束重组为单一细粒度能力单元。

## 能力

- **路线选型**：质量+预算 → ElevenLabs 云 API；零成本快速出稿 → edge-tts（微软神经语音，非官方通道无 SLA）；隐私/离线转写 → 本地 Whisper；先定路线再写代码
- **语音合成（TTS）**：90+ 语言，模型按质量/延迟取舍——默认 `eleven_v4`（最高质量、支持 `[whispers]`/`[laughs]` 等音频标签），实时对话用 `eleven_v4_turbo`（~100ms）或 `eleven_flash_v2_5`（~75ms、最低成本）；长旁白用 `eleven_multilingual_v2`（超长文本最稳）
- **音色控制**：`stability`（低=更有情感起伏，高=稳定可预期）与 `similarity_boost`（高=更贴近原声但可能放大瑕疵）；v4 不支持 `style`/`speed`/SSML，别照搬 v2/v3 参数
- **音效生成（SFX）**：文本描述 → 环境音/UI 提示音/影视 impact；`duration_seconds` 0.5–30s（null 自动）、`loop=true` 无缝循环（v2 模型）、`prompt_influence` 0–1 控制贴合度；提示词写具体："Heavy rain on a tin roof" 优于 "Rain"
- **语音转写（STT）**：`scribe_v2` 批量转写，词级时间戳（`timestamps_granularity="word"`）、说话人分离（`diarize=true`）、热词提示（`keyterm_prompt` 最多 100 个专有名词）；字幕产出直接用词级时间戳导出 SRT
- **长文本拼接纪律**：分段生成时传 `previous_text`/`next_text` 做 request stitching，消除段间爆音、不自然停顿与音色漂移
- **交付规格**：Web/App 用 `mp3_44100_128`；实时处理用 `pcm_24000`；电话系统用 `ulaw_8000`；存档用 `wav_44100`；带混响/声像（pan）的语音会强制输出立体声，电话格式会拒绝

## 使用方式

在 Claude Code 中使用 `/audio-generation` 调用。

```
/audio-generation 把这段产品介绍文案做成 60 秒中文旁白，预算敏感
/audio-generation 给我的 App 生成 5 个 UI 提示音和一段循环环境音
/audio-generation 转写这段 40 分钟访谈录音，区分两位说话人并出 SRT 字幕
```

## 工作流

1. **定任务类型** — 旁白（TTS）/ 非语音音频（SFX）/ 转写（STT），三条路线互不混用
2. **选路线与模型** — 按「能力」第 1 条决策；成本敏感先问预算，别默认上商业 API
3. **配参数** — TTS：voice_id + stability/similarity_boost + 文本规范化（数字日期读法）；SFX：duration + loop + prompt_influence；STT：diarize/timestamps/keyterm 按需开
4. **小样验证** — 先出 10-15 秒试听再批量；长文分段验证 stitching 边界；转写抽 3 处专有名词核对
5. **批量交付** — 统一输出格式与采样率；记录 voice_id/model/参数入档可复现；`x-character-count` 响应头跟踪用量成本

## 适用场景

- 独立开发者做产品演示旁白、App 语音播报与 UI 音效
- 内容创作者做短视频配音、播客片头、访谈转写与字幕
- 游戏开发者做环境音与打击音效（配合 `indie-game-developer`）
- 会议/通话录音转写与说话人分离

## 限制

- 商业 API 需 `ELEVENLABS_API_KEY` 且按字符计费；edge-tts 走微软非官方通道，免费但无 SLA、音色有限
- 不做音乐生成（旋律/编曲属另一能力域，本仓库与上游均未覆盖）；不做实时语音对话搭建（见 ElevenLabs `realtime` 文档）
- 声音克隆必须持有授权：不克隆、不仿冒真人声音，版权与肖像风险自担
- 视频内配音/字幕的最终合成走 `video-editing`，本技能只产音频与字幕文件
- 中文长文本的英文专有名词混读需人工抽检，`language_code` 仅部分模型支持
