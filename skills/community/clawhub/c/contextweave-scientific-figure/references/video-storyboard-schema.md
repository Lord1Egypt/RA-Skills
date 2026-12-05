# Storyboard reference · `cw-presentation-motion-v1`

A storyboard is a UTF-8 JSON object paired with a structured ContextWeave SVG. The V5 player addresses elements by decoded CW IDs, including container prefixes and edge indices. Start with the inventory from `--video_stage inspect`. [Export workflow](ops/local-video-export.md) · [Seven-scene English storyboard](examples/fractional_rf_en.motion.json)

## Document fields

| Field | Meaning |
| --- | --- |
| `schema`, `case_id` | Use `"cw-presentation-motion-v1"` and a case identifier. |
| `lang` | `en` or `zh`. Controls player labels, typography, default brand text and speech tempo. The CLI accepts `--lang auto` to detect the language from the SVG's labels. |
| `platform_preset` | Preset from the table below. An explicit preset sets the video format, width and height. |
| `format`, `width`, `height`, `fps` | Aspect ratio, pixel dimensions and positive integer frame rate. The player supports older storyboards with explicit dimensions. Default is 1080 × 1920 at 30 fps. |
| `max_camera_scale` | Positive maximum base zoom, default 1.85. Close-ups reserve room for 1.6% camera drift. |
| `eyebrow`, `title`, `subtitle`, `brand_footer` | Header, main title, subtitle and caption-card credit. Empty `brand_footer` hides the credit. |
| `promo_cta` | Optional closing credit. Fields are `enabled`, `brand`, `tagline`, `cta_hint` and `url`. The closing badge displays the hint first, then the URL. |
| `hide_svg_ids` | Full IDs to hide, including their companion layers. Plate title and rule are common choices. |
| `content_plate_crop` | Optional `[left, top, right, bottom]` in plate-relative coordinates from 0 to 1, with increasing bounds. Default `[0.06, 0.03, 0.53, 0.94]`. Omit for structural SVGs. |
| `watermark`, `tts`, `bgm`, `cover` | Optional objects described below. |
| `scenes` | Nonempty array in playback order. |
| `svg_inventory` | Optional scaffold snapshot. The player indexes the embedded SVG at load time. |

The inventory includes `view_box`, `document_title`, `detected_lang`, `plate`, `specials`, `nodes`, `edges`, `inhibit_bars` and `appendices`. Nodes and edges have an ID, additional classes, a label and a title. Edges record `source`, `target`, `is_inhibit` and `inhibit_bar_id`. A bar records its `edge_id`. Appendices record transforms and titles. `plate` contains its ID and image bounds when present and is `null` for Track 1. Standalone inspection also reports `svg_path`.

## Layout and cover

| Platform preset | Video size | Header height | Viewport top / height | Caption bottom / right inset |
| --- | --- | --- | --- | --- |
| `xhs-9x16` | 1080 × 1920 | 206 | 200 / 1216 | 306 / 40 |
| `shorts-9x16`, `reels-9x16`, `tiktok-9x16` | 1080 × 1920 | 216 | 210 / 1170 | 350 / 110 |
| `x-16x9`, `linkedin-16x9` | 1920 × 1080 | 138 | 132 / 740 | 28 / 48 |
| `social-1x1` | 1080 × 1080 | 132 | 126 / 742 | 24 / 36 |

Cover dimensions are independent. `cover.aspect` accepts `3:4` (1080 × 1440), `16:9` (1280 × 720) or `9:16` (1080 × 1920). The wide layout places the title and highlights at left and the figure at right. The default is 3:4. Older explicit cover dimensions are supported when no aspect is selected. `--cover-aspect` overrides the storyboard.

The `cover` object also accepts `eyebrow`, `headline_top`, `headline_accent`, `play_badge`, `camera_pad` and `highlights`. A highlight has `num`, `title`, `sub` and `color`. If omitted, up to three detail scenes supply cards. Open the HTML with `?cover=1` to preview.

## Scenes and beats

| Scene field | Meaning |
| --- | --- |
| `id` | Unique ASCII letters, digits, underscores or hyphens. Used in keyframe and audio filenames. |
| `duration`, `duration_frames` | Positive seconds, or integer frame counts for every scene. Silent rendering snaps cumulative scene boundaries to frames. Narration uses the authored duration as a minimum. |
| `accent`, `short_label` | CSS color and a short chapter label. The contact sheet uses the same label. |
| `badge`, `headline`, `caption` | Small caption-card heading, scene headline and explanatory copy. |
| `narration`, `srt_text` | Spoken text and optional display subtitles. Every scene needs narration for TTS. SRT falls back to narration, then headline and caption. |
| `camera_targets` | Array of decoded node or edge IDs. `@all_content` contains visible nodes, edges, labels, inhibition bars and the optional plate crop. `@plate_crop` names the physical subject in a plate figure. Use `@all_content` for structural figures. |
| `camera_pad`, `camera_auto_include_edges` | Relative camera padding, default 0.05. By default close-ups include beat edges, labels, endpoints, non-container nodes and callouts. Use `false` for fully manual framing. |
| `show_all`, `ambient_flow` | Show the overview immediately and optionally animate particles along visible paths. An opening overview yields a first keyframe at time zero. |
| `is_finale` | Marks the recap and reserves 0.85 s after the last spoken line. Legacy `overview` and `finale_overview` IDs also receive this timing. |
| `dim_previous`, `keep_focus_nodes` | Dim earlier reveals and list the nodes or containers that should stay prominent. Beat edges stay in focus. |
| `hold_at` | Local time in seconds at which the reveal and camera stop advancing. Ambient particles and watermark drift continue. |
| `beats` | Array of reveal cues in ascending local time. Defaults to an empty array. |

| Beat field | Meaning |
| --- | --- |
| `at` | Seconds since scene start, default 0. |
| `nodes`, `edges` | Arrays of IDs to reveal. Picture and label companions follow their node. Inhibitory edges retain the original `cw_inhibit` styling and `.__cw_bar_false` geometry. |
| `node_dur`, `edge_dur` | Reveal durations in seconds. Defaults are 0.42 and 0.80 respectively. |
| `pulse` | IDs of nodes to highlight briefly. |
| `thermal_glow`, `callout_from_title` | Thermal focus node and annotation. Use `true` for its own SVG title or a different node ID for that title. |
| `ambient_flow` | Start particles at this beat. In an overview, an enabled ambient beat starts the particles at time zero. |

Reveals accumulate from the first explicit beat for each ID. An overview displays the whole diagram for that scene. The transition into a detail scene fades unrevealed elements over 0.38 s. Camera transitions take up to 0.50 s or 18% of the scene duration. For voiced scenes, beat timings scale between 0.22 s and 0.50 s before the end.

## Watermark

Set `watermark.enabled` to `true` to show the overlay. `mode: "diagonal-anti-theft"` uses a repeating SVG grid and center stamp. The default mode uses a corner badge. `text` and `subtext` set the words, `angle` sets rotation (diagonal default −28°), and `opacity` ranges from 0 to 1 (diagonal default 0.18, corner default 0.28). `drift` moves the grid and `corner_badge` controls the separate corner overlay.

## Narration, music and subtitles

`tts` accepts `provider`, `model`, `voice` and `speed`. CLI overrides take precedence. Switching providers takes defaults from the newly selected provider. Default tempo is 1.08× for English and 1.22× for Chinese, within 0.75–1.60×. Audio is opt-in.

| Provider | Default model | Default voice | Credential |
| --- | --- | --- | --- |
| `edge-tts` (scaffold default) | `edge-tts` | `en-US-AndrewMultilingualNeural` or `zh-CN-YunxiNeural` | Key-free, requires the `edge-tts` Python package and provider connectivity |
| `openai` | `gpt-4o-mini-tts` | `onyx` | `OPENAI_API_KEY` |
| `elevenlabs` | `eleven_multilingual_v2` | George | `ELEVENLABS_API_KEY` |
| `dashscope` | `qwen3-tts-flash` | `Neil` | `DASHSCOPE_API_KEY` |

Cache entries hash provider, text, model and voice. The raw audio can be shared across layouts. The Python engine accepts `--audio-dir` for the cache and `--audio-output-dir` for separate derived files. It normalizes audio to 48 kHz PCM, uses pitch-preserving tempo changes and embeds MP3 in the offline player. The provider environment variable takes precedence over the direct engine’s `--tts-key-file`.

`bgm` accepts `enabled`, `style` (`none` or `tech-pulse`), `bpm` (108 by default) and `duck_db` (−18 by default). The Node CLI enables music with `--bgm_style tech-pulse`. Music plays on its own or lowers under speech. NumPy and SciPy are optional.

SRT is UTF-8, with up to two lines of 42 characters per cue. Longer text is split within the scene. Voiced cues begin 0.14 s after the start and end up to 0.12 s after speech, leaving 0.04 s before the scene ends. Silent cues span the scene with the same 0.04 s end margin.

## Direct Python CLI

```sh
python scripts/render_motion_video.py --check-env
python scripts/render_motion_video.py --inspect-svg figure.svg
python scripts/render_motion_video.py --scaffold-storyboard --svg figure.svg --lang auto --platform-preset x-16x9 --out figure.motion.json
python scripts/render_motion_video.py --svg figure.svg --storyboard figure.motion.json --out-html figure_motion.html --out-srt figure.srt
```

The direct engine uses hyphenated flags such as `--tts-provider` and `--tts-voice`. The unified Node CLI uses `--tts_provider` and `--tts_voice`. Both default to silent output. [Complete Node CLI reference](ops/local-video-export.md)

中文作者可先用 `--video_stage inspect` 获取节点与连线的完整 ID，在分镜中填写每幕标题、节拍和口播。`--lang auto` 依据图中标签识别中英文，结构图全景使用 `@all_content`。开启配音后字幕随真实音频时长对齐。
