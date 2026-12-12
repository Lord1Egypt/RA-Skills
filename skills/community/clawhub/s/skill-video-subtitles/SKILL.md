---
version: 1.0.0
name: skill-video-subtitles
display_name: 本地视频批量生成字幕
display_name_en: Local Video SRT Subtitle Generator
description_zh: 本地音视频批量生成SRT字幕，词级时间戳、自动断句、双语可选，含离线门户翻页。
description_en: Generate SRT subtitles from local media with word-level timestamps and a browsing portal.
description: Generate SRT subtitle files from local audio/video files with local ASR — accurate word-level timestamps, automatic line-length splitting, monolingual or agent-translated bilingual (original + Chinese) SRT, single file or batch. 当用户提供本地音频/视频文件并要求生成字幕、SRT、字幕文件、双语字幕、批量加字幕时使用。Everything runs locally; files are never uploaded.
license: MIT
compatibility: Python 3.10+, faster-whisper
---

# Local Video/Audio SRT Subtitle Generator

Generate SRT subtitle files from the user's own local media with local ASR
(faster-whisper): word-level timestamps, automatic line splitting, optional
bilingual (original + Chinese) output. No upload, no account, no network service.

## Non-negotiable rules

1. **Local only.** Never upload media; never call a network transcription API.
2. **Never invent lines.** A cue must come from detected speech. If no speech is
   found, say so instead of writing an empty or fabricated SRT.
3. Keep cues readable: max 2 lines per cue, each line ≤ ~42 characters for CJK or
   ~84 for Latin text (script handles splitting).
4. Timestamps must be monotonically increasing and within the media duration.
5. Do not run `git commit` or `git push` unless explicitly asked.

## Setup once

```sh
python -m pip install -r scripts/requirements.txt
```

First run downloads the Whisper model (~464 MB for `small`); in mainland China set
`HF_ENDPOINT=https://hf-mirror.com` if the download fails.

## Workflow

### 1. Generate the SRT

One file per call, or batch by passing multiple `--media` arguments (model loads
once):

```sh
python scripts/srt.py --media "<file>" --out "<same-folder>/<name>.srt"
```

Options: `--model small|medium|large-v3`, `--language auto|en|zh|...`,
`--max-chars 42`, `--device cpu|cuda`. To skip re-transcription when a transcript
from 播客录音转双语逐字稿 already exists: `--from-transcript <dir>/transcript.json`.

Output: UTF-8 (with BOM) SRT, standard `HH:MM:SS,mmm --> HH:MM:SS,mmm` cues.

### 2. Verify

- Cue count is plausible for the media duration (speech, not silence).
- First cue starts near the first spoken words; last cue ends before media end.
- Open the SRT text and spot-check a few cues against the media if possible.

### 3. Bilingual SRT (when asked)

The script writes the original-language SRT. For a bilingual (original + 中文)
version, translate each cue's text yourself from the transcript evidence and write
a second file `<name>.zh.srt` with the same timestamps, two text lines per cue
(original line, then Chinese). Never shift timestamps when translating.

### 4. Batch delivery

For multiple files, produce one SRT beside each media file (same basename), then
report the file list with cue counts.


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

- **No speech detected:** report it; do not emit an empty SRT silently.
- **Unsupported codec:** ask for a converted mp4/mp3/wav copy.
- **Wrong language detected:** rerun with an explicit `--language`.