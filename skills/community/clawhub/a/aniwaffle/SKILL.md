---
name: aniwaffle
description: Work with Aniwaffle Text to Speech — write or tag expressive TTS scripts (emotion, delivery, human sounds, stereo positioning), generate speech with the aniwaffle CLI, or integrate the Aniwaffle TTS HTTP, WebSocket streaming, long-form jobs, or OpenAI-compatible APIs.
---

# Aniwaffle Text to Speech

Choose the path that matches the user's task before running commands or installing packages.

## 1. Write or tag expressive TTS scripts

Use this path when the user wants to draft dialogue, narrations, voice dramas, or headphone/ASMR scripts for Aniwaffle, or add inline emotion, delivery, human-sound, or stereo position tags to existing text. **No CLI install or API key is required for scripting.**

- Read [`references/scripting.md`](references/scripting.md) before writing or tagging any script.
- Core rules at a glance:
  - Only use the closed Waffle tag set in `references/scripting.md` (lowercase).
  - Position (Stereo only), emotion, and delivery are **paired** `<tag>…</tag>`; human sounds are **single** `[sound]` brackets.
  - Nest strictly from outside in: `position` → `emotion` → `delivery` (one span per layer, never crossing).
  - Never place `[sound]` alone between two closed spans (`</…> [sound] <…>` can render silent); put it inside a span next to spoken words.
  - Don't add `[sound]` for vocalizations already spelled out in text (`はぁ`, `ふふ`, `哈哈`, `haha`, `mmh`).
  - Never use adult tags (`<aroused>`, `[panting]`, `[licking]`) unless the user explicitly asks for adult audio and has adult audio enabled on their workspace.
  - When asked to tag an existing script, insert tags only and keep the user's spoken words intact unless they ask for rewrites.

## 2. Generate speech or manage keys with the CLI

Use `@aniwaffle/cli` (`aniwaffle`, Node.js 20.3+) when the user wants to list voices, audition scripts from a terminal, or create a workspace API key:

```bash
npm install -g @aniwaffle/cli
aniwaffle login
aniwaffle organizations list
aniwaffle organizations use -f organizationId='<WORKSPACE_ID>'
aniwaffle voices list
```

- **Ask before spending workspace credits:** `aniwaffle tts generate` spends workspace credits. Confirm voice, model, and text with the user before generating audio.
- Generate speech to a file (uses CLI login, not an API key; PCM is saved as WAV):

```bash
aniwaffle tts generate -f voiceId='<VOICE_ID>' -f text='<SCRIPT>' -f outputFormat=pcm_48000 --output line.wav
```

- For Waffle Stereo, add `-f model='waffle:0.1-stereo-preview'` (PCM output required).
- For non-interactive or remote agents, pass `--json`, `--no-open`, and `--input '{}'` where needed. Full CLI reference: `https://aniwaffle.com/docs/cli.md`.

## 3. Integrate the Aniwaffle TTS API

Choose the endpoint that matches the app:

- **One-shot speech (`POST /v1/tts`):** complete text in, audio out. Reference: `https://aniwaffle.com/docs/quickstart.md` and `https://aniwaffle.com/docs/api-tts.md`.
- **Realtime streaming (`wss://aniwaffle.com/v1/tts/stream`):** stream text in segments (e.g., from an LLM) and receive audio chunks as they generate; close every paired tag before `flush` or `stop`. Reference: `https://aniwaffle.com/docs/streaming.md`.
- **Long-form jobs (`POST /v1/tts/jobs`):** asynchronous background synthesis for long scripts. Reference: `https://aniwaffle.com/docs/long-form-audio.md`.
- **Stereo (`waffle:0.1-stereo-preview`):** native 2-channel interleaved 16-bit PCM (`pcm_24000`, `pcm_44100`, `pcm_48000`). Reference: `https://aniwaffle.com/docs/stereo.md`.
- **OpenAI-compatible speech (`POST /v1/audio/speech`):** for SDKs or tools supporting a custom OpenAI TTS base URL. Reference: `https://aniwaffle.com/docs/openai-compatible.md`.
- **Authentication & security:** create workspace `awp_` keys on the server (`aniwaffle keys create` or Studio) and keep them in a backend secret manager. Never ship an `awp_` key in browser or mobile code — mint short-lived stream tokens with `POST /v1/tts/stream-tokens` instead. Reference: `https://aniwaffle.com/docs/authentication.md`.
- **Regions:** US `https://aniwaffle.com`, Japan `https://jp.aniwaffle.com`.
- **Errors:** handle by stable `code` and `retryable`, never by `detail` text. Reference: `https://aniwaffle.com/docs/errors.md`.

## Full Documentation Index

- Entry index: `https://aniwaffle.com/llms.txt`
- Emotion and sound tags: `https://aniwaffle.com/docs/emotion-tags.md` (Japanese: `https://aniwaffle.com/docs/ja/emotion-tags.md`)
- Stereo and positioning: `https://aniwaffle.com/docs/stereo.md` (Japanese: `https://aniwaffle.com/docs/ja/stereo.md`)
- Complete docs (fetch only when the whole reference is needed): `https://aniwaffle.com/llms-full.txt`
