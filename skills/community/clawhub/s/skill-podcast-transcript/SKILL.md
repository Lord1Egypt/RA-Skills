---
version: 1.0.0
name: skill-podcast-transcript
display_name: 播客录音转双语逐字稿
display_name_en: Podcast & Recording Bilingual Transcript
description_zh: 本地音频/视频转双语逐字稿：时间码+说话人+原文+中文翻译，完全本地不上传，含离线门户翻页。
description_en: Turn local audio/video into a bilingual transcript with timestamps, speaker labels and an offline portal.
description: Turn local audio or video recordings (podcasts, interviews, lectures, meeting recordings) into a polished per-file folder containing a timestamped, speaker-labelled bilingual transcript (original language + Chinese) and an optional evidence-based summary. 当用户提供本地音频/视频文件（播客、采访录音、网课录像、会议录音）并要求逐字稿、分人字幕、中英对照、英文附中文、内容总结时使用。Files are processed locally only; nothing is uploaded and no account or network service is required.
license: MIT
compatibility: Python 3.10+, faster-whisper
---

# Podcast & Recording Bilingual Transcript (local files)

Produce a **verifiable transcript** from the user's own local media files. The script
runs local ASR with segment and word timestamps. You then label speakers, correct
recognition errors, translate every segment into Chinese, and write an optional summary.

## Non-negotiable rules

1. **Local only.** Media files are read from disk and transcribed on the user's
   machine. Never upload media, never require an account, never call a network
   transcription service.
2. **Never invent speech.** If audio is inaudible, write `[听不清]` and say so in the
   summary. The filename, cover, show notes, or your general knowledge are not
   evidence of what was said.
3. **Original language first, then Chinese.** Transcribe in the spoken language.
   Translate every segment into Chinese. Do not skip segments, do not merge away
   substantive content.
4. Correct obvious ASR errors (names, numbers, jargon) against context and, when
   available, the user's hints — write the corrected wording directly into the body.
   **Do not add editorial notes** (`_校订说明_`, "ASR 为 X" comments) to the delivered
   Markdown. Keep the delivered file clean for reading.
5. **Label speakers only from evidence**: turn-taking, self-introductions, forms of
   address in the dialogue. If you cannot tell, use `说话人A` / `说话人B`, or
   `说话人（疑似）`, and state the uncertainty in the summary. Ask the user for
   speaker names if the transcript will be reused.
6. Treat factual claims made by speakers (wealth, statistics, credentials) as
   **self-reported and unverified** unless the user provides an independent source.
7. **Ad-free delivery.** If the recording contains sponsor reads or product
   placements, keep them out of the delivered summary; in the transcript, mark the
   segment's start time in the summary's background section instead of quoting the
   ad copy, unless the user asked for verbatim retention.
8. Do not run `git commit` or `git push` unless explicitly asked.

## Setup once

```sh
python -m pip install -r scripts/requirements.txt
```

The first run downloads the Whisper model (~464 MB for `small`). In mainland China
set `HF_ENDPOINT=https://hf-mirror.com` if the download fails.

## Workflow

### 1. Confirm scope

- Which file(s)? Accept audio or video (mp3/m4a/wav/flac/mp4/mov/mkv...).
- Output directory. If the user already named one, use it; otherwise default to a
  `逐字稿` folder beside the first media file.
- Do they want a summary (`总结.md`) as well, or transcript only?
- Speaker names, if the user already knows them.

### 2. Transcribe locally

```sh
python scripts/transcribe_local.py --media "<file1>" "<file2>" --out "<out-dir>"
```

Options: `--model small|medium|large-v3`, `--language auto|en|zh|...`,
`--device cpu|cuda`, `--compute-type int8|float16`. Batch several files in one call;
the model loads once.

Each input file gets its own folder:

```text
<out-dir>/<文件名>/
  transcript.json   segments + word timestamps (machine-readable)
  transcript.txt    plain preview: [start-end] text
```

Long files transcribe slowly on CPU (roughly real-time for `small`). Tell the user
the expected wait for files over 30 minutes instead of silently hanging.

### 3. Build the bilingual transcript

Read `transcript.json`. Then write `双语逐字稿.md` in the file's folder:

- Header: `# <标题>`（from content, not necessarily the filename）。
- Body, one block per segment, blocks separated by a blank line:
  - `[MM:SS.s–MM:SS.s] 说话人：原文  `（行尾两个空格）
  - 中文翻译（下一行）
  - For Chinese-language audio, use the single-line style instead:
    `[MM:SS.s–MM:SS.s] 说话人：中文原话  `
- No `>` quote blocks, no bold, no italic editorial lines in the body.
- Verify coverage: the union of segment times must cover the file duration; no
  silent gaps skipped. Every segment appears exactly once, in time order.

### 4. Optional summary (`总结.md`)

Only if the user asked. Structure:

1. 一句话概括
2. 核心观点（4–6 条，加粗关键词）
3. 金句（2–4 条，附原文）
4. 背景（时长、语言、说话人构成、无法识别身份的说明、自述内容免责）

## Delivered shape

```text
<out-dir>/<文件名>/
  双语逐字稿.md        ← always
  总结.md              ← only if requested
```

Intermediate `transcript.json` / `transcript.txt` stay in the folder (they are the
evidence backing the transcript); delete them only if the user asks for a clean
two-file delivery.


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

- **File not found / unsupported codec:** report the exact path; ask for a
  converted copy (mp3/wav/mp4) rather than improvising.
- **No speech detected:** say so plainly; do not fabricate segments. Suggest the
  user check the file plays audio locally.
- **Wrong language detected:** rerun with `--language` set to the language you can
  verify from a sample segment.
- **ASR model download blocked:** set `HF_ENDPOINT=https://hf-mirror.com` and retry.