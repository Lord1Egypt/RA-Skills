---
version: 1.0.0
name: skill-highlight-clipper
display_name: 视频金句切片器
display_name_en: Video Highlight Clipper
description_zh: 本地视频按转写挑金句并精确切成带声音短片，含离线门户翻页。
description_en: Cut highlight clips from local video driven by its transcript, with a browsing portal.
description: Cut highlight clips out of a local video driven by its verified transcript — transcribe locally, pick the strongest moments (key quotes, punchlines, climaxes), then export frame-accurate short clips (mp4 with sound) ready for reposting. 当用户提供本地视频并要求切片、截取金句、提取精彩片段、做短视频素材、按内容剪出多段时使用。Everything runs locally; files are never uploaded.
license: MIT
compatibility: Python 3.10+, faster-whisper, PyAV
---

# Video Highlight Clipper (transcript-driven, local)

Workflow: transcribe the user's video locally → read the transcript → choose the
highlight moments with evidence → cut frame-accurate clips with sound.

## Non-negotiable rules

1. **Local only.** Never upload media; no network ASR.
2. **Never invent speech.** Highlights are chosen from the transcript. Each clip's
   title must quote or paraphrase what is actually said inside its time range.
3. Clips must contain complete sentences: never cut a sentence in half. Extend the
   range to the previous/next sentence boundary when needed.
4. Do not run `git commit` or `git push` unless explicitly asked.

## Setup once

```sh
python -m pip install -r scripts/requirements.txt
```

First ASR run downloads the Whisper model (~464 MB for `small`); in mainland China
set `HF_ENDPOINT=https://hf-mirror.com` if the download fails.

## Workflow

### 1. Transcribe

```sh
python scripts/transcribe_local.py --media "<video>" --out "<out-dir>"
```

→ `<out-dir>/<文件名>/transcript.json`.

### 2. Pick highlights

Read `transcript.json` and select moments by these signals, in order of value:

- quotable lines (advice, punchlines, definitions, contrarian takes)
- emotionally strong or surprising turns
- self-contained answers that make sense without the question

For each pick record the exact segment `start`/`end` you want included. Prefer
30–90 s clips that stand alone. Tell the user how many you picked and why.

### 3. Cut

Write a `ranges.json`:

```json
[
  {"start": 12.3, "end": 25.0, "title": "别在顺境里沉溺享乐"},
  {"start": 51.2, "end": 74.8, "title": "穷人担心价格富人关注价值"}
]
```

Then:

```sh
python scripts/clip_ranges.py --media "<video>" --ranges ranges.json \
  --out "<out-dir>/clips" --crf 20
```

Output: `clip_01_<标题>.mp4 ...` — H.264 + AAC, frame-accurate, with sound.

### 4. Verify and deliver

- Open each clip: it starts on a complete sentence and ends on one.
- Report per clip: filename, duration, the quoted line(s) it contains.
- Clean up `ranges.json` from the delivery folder if the user wants only clips.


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

- **No speech detected:** report; a transcript-driven cut is impossible — offer
  manual time ranges from the user instead.
- **A clip fails to cut:** report which range failed; do not deliver a truncated
  file.
- **Very long video:** transcribing takes roughly real-time on CPU; warn the user
  before starting.