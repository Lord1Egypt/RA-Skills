---
version: 1.0.1
name: skill-video-transcript
display_name: 视频转双语逐字稿
display_name_en: Video to Bilingual Transcript
description_zh: 给一个本地视频/音频文件或公开视频链接，产出合成音轨的MP4+总结+中英对照逐字稿，支持批量与离线门户翻页浏览。
description_en: A local media file or a public video link produces an MP4 with muxed audio, a summary, a bilingual transcript, and an offline portal for browsing.
description: Turn one or more interview videos, or a public creator profile, into a per-video folder containing a complete speaker-labelled transcript with a Chinese translation and an evidence-based content summary. 当用户提供本地视频/音频文件或公开视频链接（douyin.com、v.douyin.com、B站、YouTube 等），要求完整逐字稿、分人字幕、中英对照、英文附中文、内容总结、批量整理博主作品时使用。输入优先用用户自有文件；公开链接只访问公开页面，never import the user's browser cookies and never bypass login or platform restrictions.
license: MIT
compatibility: Python 3.10+, Playwright Chromium or Google Chrome, faster-whisper
---

# Video to Bilingual Transcript

Produce a **verifiable transcript**, not a paraphrase of the title or description.
Inputs, in order of preference: (1) a **local media file** the user provides (most
stable, no platform dependency), (2) a **public video link** (Bilibili, YouTube,
Douyin, etc.), or (3) a **public creator profile** for batch listing. For links,
the script obtains public page metadata and the public media stream from an
isolated browser session; for local files, skip the capture step. Either way the
script runs local ASR timestamps and one-second visual evidence. You then
use those materials to label speakers, correct recognition errors, translate into
Chinese, and write a summary.

## Non-negotiable rules

1. Use public access only. Do not read cookies from the user's browser, ask for a
   password, sign in, call private APIs, or bypass a login/captcha/access control.
2. The isolated Playwright profile is disposable. Use it only for the current
   public page and delete it after capture.
3. Never invent speech. If audio is inaudible, write `[听不清]` and explain. The
   title, hashtags, cover, comments, or your general knowledge are not evidence
   of what was said.
4. Work in the *original spoken language* first, then translate every segment
   into Chinese. Correct obvious ASR errors against the audio/visible subtitles
   and write the correct, fluent wording directly into the body — but do NOT add
   any editorial note explaining the correction (see rule 10). Do not invent
   speech or drop substantive content; meaningful repetition may be kept if it
   is part of what was actually said.
5. Label speakers only from audiovisual evidence (who moves their mouth, who
   holds the microphone, turn-taking). If identity is uncertain, use
   `采访者（疑似）` or `受访者（疑似）` and state the uncertainty.
6. Treat a guest's wealth, income, title, biography and business claims as
   **self-reported and unverified** unless the user provides an independent
   source. Say so in the summary. Do not turn an interview into a factual
   endorsement.
7. Do not describe the upload date as the date of the interview unless metadata
   proves it. Do not turn phrases such as "20 years ago" into the age of the
   recording.
8. Do not run `git commit` or `git push` for the user unless explicitly asked.
9. **Ad-free final output.** The delivered `总结.md` must contain no advertising,
   sponsorship or product-placement content anywhere: not in the one-line
   summary, key points, quotes, background/context notes, nor the transcript
   body. Delete entire promotional segments from the transcript. A brand that
   is part of the guest's identity (e.g. "奥迪A8车主", "Hobby Lobby 创始人",
   "Outback 联合创始人") is identity, not advertising — keep it.
10. **Clean reading environment — no editorial/ASR notes in the delivered
   transcript.** The delivered transcript contains only dialogue (original +
   Chinese). Do NOT include `_校订说明_`, ASR-correction notes, "合并相邻X段"
   notes, or any italic editorial lines. Apply every correction silently by
   writing the correct word in the body. `report.json`'s `note` field is
   internal cross-checking evidence only and must never appear in the delivered
   Markdown.

## Before starting

Ask only for information that is still missing:

- Public creator-profile URL, or one/more public video URLs.
- Whether the user wants every video, or a selected subset. For a profile with
  many posts, list candidates first and wait for selection.
- Output root directory. If the user already named one, use it.
- Preferred speaker names. Otherwise use `采访者` and `受访者`.

The scripts print ASCII status messages and write UTF-8 JSON/Markdown, so they
are safe in Windows terminals.

## Setup once

From this skill directory:

```sh
python -m pip install -r scripts/requirements.txt
python -m playwright install chromium
```

If Google Chrome is already installed, set `browser.channel` to `"chrome"` and
the Playwright browser download can be skipped. In mainland China, set
`HF_ENDPOINT=https://hf-mirror.com` before the first ASR run if the model cannot
be downloaded directly.

Copy `config.example.json` to `config.json` and edit the output root, browser,
ASR, and frame settings. **Do not put a user-specific path in the shipped
example.** Resolve relative output paths against the config file.

## Workflow

### 1. List public works from a creator profile

```sh
python scripts/video_tool.py author \
  --url "https://www.douyin.com/user/..." \
  --config config.json
```

The command saves the author DOM, screenshot, captured public post-response
JSON, and a normalized `author_videos.json`. Read that file, show the user the
titles, durations and URLs, and wait for their selection. Never substitute
unrelated footer/promoted video links for the creator's works. If the page shows
a service error and the list is empty, report that public access failed; do not
fabricate a list or start using the user's cookies.

### 2. Fetch one selected public video

Skip this step when the input is a **local media file**: create the per-video
folder under the output root, put the file at `<video-folder>/media/`, and
continue with step 3.

```sh
python scripts/video_tool.py fetch \
  --url "https://www.douyin.com/video/..." \
  --config config.json
```

This creates a per-video folder under the configured output root and downloads
the public audio/video streams and page evidence. It does not transcribe yet.
Read the printed manifest path and confirm that `media/audio.*` exists and its
duration is plausible. The command verifies the downloaded MP4 with PyAV and
will fail rather than silently use a truncated segment.

If public media capture fails because the site asks for login, stop and tell the
user. Offer only legitimate alternatives: a public/share URL that plays without
login, or a local media file the user is entitled to use. Do not import cookies,
do not ask for credentials, and do not bypass the restriction.

### 3. Transcribe and extract visual evidence

From the per-video folder, use the paths in `metadata.json`:

```sh
python scripts/video_tool.py transcribe \
  --media "<video-folder>/media/audio.mp4" \
  --out "<video-folder>/evidence" \
  --config config.json

python scripts/video_tool.py frames \
  --media "<video-folder>/media/video.mp4" \
  --out "<video-folder>/evidence" \
  --config config.json
```

`transcribe` writes `transcript.json` and `transcript.txt` with segment and word
timestamps. It keeps the spoken language and does not translate. `frames` writes
one image per configured interval plus contact sheets. The stills are evidence
for hard subtitles, speaker turns and names; they are not a substitute for the
audio.

### 4. Build the editable report

```sh
python scripts/video_tool.py scaffold \
  --video-dir "<video-folder>" \
  --config config.json
```

This creates `report.json`, preseeded with all ASR segments and timing. Fill
**every** segment, not just selected highlights:

- `speaker`: use the user's names, or `采访者` / `受访者`.
- `original`: correct ASR against the audio and visible subtitles; preserve the
  actual wording. Do not add sentences that only appear in a summary card.
- `chinese`: a complete, natural Chinese translation. Do not replace it with a
  loose content summary.
- `note` (optional): note an uncertain word or an editorial on-screen caption.

Use the one-second frames to identify who is speaking and to recover names,
numbers and short words obscured by ASR. Read contact sheets first, then the
individual full-resolution frames around uncertain moments. Search ASR word
timestamps to locate the exact frame near a problematic phrase.

Then fill the summary fields:

- `summary.one_line`: one-sentence thesis of the actual interview.
- `summary.key_points`: the substantive arguments, in order.
- `summary.sections`: 2–5 sections with enough detail to be useful.
- `summary.quotes`: short verbatim lines with translations that support the
  summary.
- `summary.context_notes`: publication metadata, speaker identity caveats,
  self-reported claims, translation choices and access limitations.
- `metadata.claim_disclaimer`: required whenever wealth or achievements are
  self-reported.

Do not invent a speaker name from the account name. The creator is not
necessarily the interviewer or the guest.

### 5. Render and verify

```sh
python scripts/video_tool.py render \
  --report "<video-folder>/report.json" \
  --config config.json
```

This writes `完整逐字稿.md` and `内容总结.md` beside the report. It refuses empty
speakers/translations and warns if the labelled transcript does not cover most of
the media duration.

Verify before replying:

- Every ASR segment appears exactly once, in time order.
- The union of segment times covers the audible portion; no block was skipped.
- Speaker transitions match the visual turn-taking.
- English (or other source language) and Chinese are both present for every
  segment.
- Numbers, names and negation are checked against frames/audio.
- The summary contains only claims supported by the transcript, with
  self-reported claims explicitly marked.
- The final folder contains both Markdown files, the report JSON, the transcript
  evidence, and contact sheets.

### 6. Batch mode

For multiple selected videos, repeat steps 2–5 one video at a time. Keep one
folder per video; never combine transcripts from different videos. Report
progress only when starting a new video or when a video fails. If the user asked
for all works and there are many, confirm the scope before spending hours on
ASR.

## Output shape

```text
<output-root>/
  作者作品列表/
    author_videos.json
    author_dom.html
    author_page.png
  <video-title>-<aweme-id>/
    metadata.json
    report.json
    完整逐字稿.md
    内容总结.md
    media/
      audio.mp4
      video.mp4
    evidence/
      transcript.json
      transcript.txt
      page.png
      frames/frame_0000s.jpg ...
      contact_sheets/contact_sheet_0001.jpg ...
```

## Output purification (净化输出，强制执行)

最终交付给用户的成品文件夹必须「纯净、通顺、无干扰阅读」。校对动作在内部完成，**校对痕迹不进入交付文件**。

### 1. 无广告（no advertising）

最终 `总结.md` 的任何位置都不得出现广告/软广：

- 删除产品植入桥段的整段对话，以及品牌名、产品名、型号、卖点宣传语（例如「时空壶W4 Pro」「智界V9」「龙牙隐炽羽绒服」「马牌MC7」「欧莱雅」「岚图泰山」「毛戈平」等）。
- 一句话概括、核心观点、金句、背景段里不得提及这些产品或写「含 XX 软广/产品植入/品牌合作」。
- **保留**：受访者身份自带的品牌（如「Hobby Lobby 创始人」「奥迪A8车主」「Outback 联合创始人」）——这是身份描述，不是广告。
- 多语言采访若依赖某翻译设备，描述为「中文同传」即可，不写设备品牌。

### 2. 纯阅读环境（no editorial notes）

逐字稿只保留对白本身，**不写任何校订说明/操作备注**：

- 删除全部 `_校订说明_` 斜体行，包括「ASR 误识更正」「按字幕更正」「合并相邻X段」「字幕为 X／ASR 为 Y」等。
- 校对结果**直接体现在正文**里：用画面字幕/音频核对后的正确字词替换 ASR 错误，不另加注释。
- 渲染时：`original`/`chinese` 用校正后的通顺文本；中间产物 `report.json` 的 `note` 字段可留存作核对证据，但**绝不渲染进最终 Markdown**。
- 排版：英文采访为两行式（英文原文 + 中文翻译），纯中文采访为单行式；段间空一行；不使用 `>` 引用块、粗体、斜体。

### 3. 交付目录（delivery shape）

每个视频成品文件夹恰好 2 个文件：`<成品名>.mp4`（已合成音轨）+ `总结.md`。
`evidence/`、`media/`、`report.json`、`metadata.json`、contact sheets 等中间产物在生成成品后**立即删除**，不得留在成品目录。

## Failure handling

- **Empty author list:** the public page may be rate-limited. Save the DOM and
  screenshot, retry later, or ask for direct video URLs. Do not fabricate.
- **Playwright can't launch:** install Chromium or configure an installed
  Chrome channel. Do not fall back to the user's own browser profile.
- **No audio stream captured:** try reloading the public video once in the
  isolated session. If it still fails, stop; do not substitute a title-based
  transcript.
- **ASR language is wrong:** rerun with `--language` using the language you can
  verify from the frames. Never translate a language you have not identified.
- **A word is unclear:** inspect adjacent one-second frames and word timestamps;
  if still unclear, mark it. Never guess silently.
- **Media URL expired:** rerun `fetch`; URLs are temporary. Do not persist or
  share signed URLs.

See `references/quality-checklist.md` for a compact final QA list.