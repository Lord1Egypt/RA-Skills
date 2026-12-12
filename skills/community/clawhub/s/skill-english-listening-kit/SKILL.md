---
version: 1.0.0
name: skill-english-listening-kit
display_name: 英语精听材料生成器
display_name_en: English Intensive Listening Kit
description_zh: 本地英语音视频转精听教材：逐句双语稿+每句跟读切片+生词表+听写卷，含离线门户翻页。
description_en: Turn local English media into an intensive listening kit with per-sentence audio clips and a portal.
description: Turn a local English audio/video file into a complete intensive-listening study kit — sentence-by-sentence bilingual transcript, per-sentence audio clips for shadowing, vocabulary and collocation lists, and a blank-filling dictation sheet. 当用户提供本地英语音频/视频（播客、演讲、访谈、网课）并要求精听材料、逐句精听、跟读素材、生词表、听写材料时使用。Everything runs locally; files are never uploaded.
license: MIT
compatibility: Python 3.10+, faster-whisper
---

# English Intensive-Listening Kit Generator (local files)

Turn the user's local English media into a study kit built from **verified**
transcripts:

1. `精听逐句.md` — sentence-by-sentence: `[时间码] 原句` + 中文翻译 + 行内难点
2. `audio_clips/` — one mp3 per sentence for shadowing/repetition
3. `生词表.md` — vocabulary & collocations selected from the actual speech
4. `听写练习.md` — blank-filling dictation sheet generated from the transcript

## Non-negotiable rules

1. **Local only.** Never upload media; no account, no network ASR.
2. **Never invent speech.** Every sentence in the kit comes from `transcript.json`.
   Inaudible parts are marked `[听不清]`, not guessed.
3. **Translation, not paraphrase.** Each sentence gets a faithful, natural Chinese
   translation. Do not drop or merge sentences.
4. Vocabulary entries must appear in the transcript, with the exact quote and its
   timestamp as evidence. No cramming unrelated word lists.
5. Do not run `git commit` or `git push` unless explicitly asked.

## Setup once

```sh
python -m pip install -r scripts/requirements.txt
```

First run downloads the Whisper model (~464 MB for `small`); in mainland China set
`HF_ENDPOINT=https://hf-mirror.com` if the download fails.

## Workflow

### 1. Transcribe locally

```sh
python scripts/transcribe_local.py --media "<file>" --out "<out-dir>" --language en
```

Produces `<out-dir>/<文件名>/transcript.json` (segments + word timestamps).
Verify the language is really English before continuing; if the audio is mixed,
tell the user how much is non-English.

### 2. Build sentence clips

```sh
python scripts/make_drills.py --transcript "<out-dir>/<文件名>/transcript.json" \
  --media "<原文件>" --out "<out-dir>/<文件名>"
```

This writes `audio_clips/sentence_0001.mp3 ...` (one clip per sentence, 0.15 s
padding) and `sentences.json` (sentence list with timestamps and clip paths).

### 3. Write the study materials

Read `sentences.json`, then write in the same folder:

- **精听逐句.md** — for each sentence:
  `[MM:SS.s] 原句  `（行尾两空格）+ 中文翻译；对应音频 `audio_clips/sentence_XXXX.mp3`
- **生词表.md** — 10–25 entries max: word/phrase, 音标（如有把握）, 释义,
  原句引用（带时间码）. Choose by usefulness (frequency + learner value), not by
  rarity.
- **听写练习.md** — pick 10–20 key sentences; blank out 2–4 content words each
  with `____`, list answers at the end (答案区).

### 4. Deliver

Report: sentence count, clip folder path, total clip duration, and the three
markdown files. Keep `transcript.json`/`sentences.json` as evidence unless the user
wants a clean folder.


## Delivery portal (本地浏览门户)

产出成品文件夹后，重建门户索引，让用户用一个本地页面直接浏览全部成品：

```sh
python scripts/gen_portal.py "<用户输出目录>"
```

- 生成 `<输出目录>\portal.html`（单文件、零依赖、离线）
- 左侧按目录/博主分组，主区视频与总结同屏
- ←/→ 或 J/K 键切换上一个/下一个，无需回文件夹翻找
- 每条成品落盘后重跑一次即可刷新索引
## Failure handling

- **Not English / mixed language:** report the detected language and proportions;
  ask the user whether to proceed.
- **No speech:** say so; do not fabricate.
- **Clip cut fails for a sentence:** note the sentence as `[切片失败]` in
  精听逐句.md instead of silently dropping it.