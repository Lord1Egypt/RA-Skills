# Local video export · 本机视频导出

Run `node scripts/export_session_asset.cjs` from the installed scientific skill. Supply a structured ContextWeave SVG with its node and edge IDs, or a session ID from which to download it. Physical plates and structural diagrams such as SF-08, SF-11 and SF-14 use the same commands.

| Tier | Select it with | Local requirements and outputs |
| --- | --- | --- |
| 0 · Offline preview | `--format motion-html`, or the first `--format mp4` with no authored draft | Python 3.10+ standard library. Writes editable `<name>.motion.json` if needed, `<name>_motion.html` and `<name>.srt`. |
| 1 · Keyframes and MP4 | `--storyboard_file`, `--auto_render true`, or an explicit `keyframes` / `render` stage | Playwright, Pillow, local Chromium/Chrome/Edge and FFmpeg. Adds `<name>_cover.png`, `<name>_contact.png`, `<name>_keyframes/` and, for a full render, `<name>.mp4`. |
| 2 · Optional audio | `--tts true` or `--bgm_style tech-pulse` on a Tier 1 render | TTS retimes scenes and subtitles to speech. Local music synthesis uses NumPy and SciPy. If either is missing, the renderer prints a warning and finishes without the music. |

## Author a walkthrough

1. Inspect the figure. The inventory lists labels, IDs, endpoints, inhibition bars, annotations and an optional plate. A saved session uses the existing SVG export and download.

   ```sh
   node scripts/export_session_asset.cjs --svg_file figure.svg --video_stage inspect
   node scripts/export_session_asset.cjs --session_id SESSION_ID --video_stage inspect --output_dir motion --output_name figure
   ```

2. Create the draft and preview. Open `motion/figure_motion.html` locally. Playback, chapter navigation and seeking work offline. Add `?cover=1` to the file URL for the cover. The JSON response includes the absolute paths and a command to continue.

   ```sh
   node scripts/export_session_asset.cjs --svg_file figure.svg --format mp4 --video_stage scaffold --platform_preset x-16x9 --cover_aspect 16:9 --output_name figure --output_dir motion
   ```

3. Have the host agent use its own LLM to edit `motion/figure.motion.json`. Ground each headline in a figure label or cited relationship. Place decoded IDs in `beats[].nodes` and `beats[].edges`. Write natural speech in `narration` and publication notation in `srt_text`. Retain evidence qualifiers, arrow direction and inhibitory endpoints. [Storyboard schema](../video-storyboard-schema.md) · [Authored English example](../examples/fractional_rf_en.motion.json)

4. Review the PNGs, then render using the same storyboard. Check each camera frame for labels and edge endpoints and compare the SRT with the timeline. Add audio flags to both commands to review the voiced timing.

   ```sh
   node scripts/export_session_asset.cjs --svg_file figure.svg --format mp4 --storyboard_file motion/figure.motion.json --keyframes_only true --output_name figure --output_dir motion
   node scripts/export_session_asset.cjs --svg_file figure.svg --format mp4 --storyboard_file motion/figure.motion.json --output_name figure --output_dir motion
   ```

For a quick silent preview before editing, use `--format motion-html`. For a direct MP4 preview of the default scaffold, use `--format mp4 --auto_render true`.

## Host setup and recovery

```sh
node scripts/export_session_asset.cjs --video_stage check
python -m pip install playwright pillow imageio-ffmpeg
python -m playwright install chromium
```

The check needs no source file. Its JSON includes Python version, resolved executables, module availability, missing MP4 dependencies and install commands for the selected interpreter. System FFmpeg also works. Use the Chromium install command when a local browser is unavailable. For Edge speech install `python -m pip install edge-tts`. For synthesized music install `python -m pip install numpy scipy`.

`LOCAL_PYTHON_MISSING` means the launcher could not find Python 3.10+. Point `CW_PYTHON` at an interpreter or virtual environment executable. `CW_BROWSER_PATH` and `CW_FFMPEG_PATH` select alternative binaries. On `LOCAL_VIDEO_DEPS_MISSING`, the CLI exits with code 1 and returns the saved storyboard, HTML and SRT paths along with the installation commands. Reuse the same draft after installing the dependencies.

## CLI options

| Option | Accepted values and behavior |
| --- | --- |
| `--help`, `-h` | Show usage offline. |
| `--format`, `-f` | `video` and `mp4` are aliases. `motion-html` always builds the silent Tier 0 player. Session document formats are `svg`, `pptx`, `pptx-native`, `pptx-svg`, `pptx-legacy`, `vsdx`, `vsdx-native`. |
| `--svg_file` or `--session_id` / `-s` | Read an SVG from disk, or request the existing SVG asset for the session. |
| `--video_stage` | `check` reports host capability. `inspect` emits the SVG inventory. `scaffold` creates a draft. `keyframes` renders only PNGs and the player. `render` encodes MP4. A stage alone selects local video. |
| `--storyboard_file` | Path to an authored `cw-presentation-motion-v1` JSON. Reuse it across layouts. |
| `--auto_render` | `true` renders a fresh scaffold immediately. Default `false`. |
| `--output_dir` / `-o`, `--output_name` / `-n` | Output folder and basename without extension. Defaults to the working directory and the SVG stem or session-derived name. |
| `--lang` | `auto` (default), `en` or `zh`. Auto detects CJK in the source labels. Sets player and scaffold language. Supply translations in the source SVG and storyboard. |
| `--platform_preset` | `x-16x9`, `linkedin-16x9`, `shorts-9x16`, `reels-9x16`, `tiktok-9x16`, `social-1x1`, `xhs-9x16`. Uses the storyboard layout when supplied. Scaffold default is `xhs-9x16`. |
| `--cover_aspect` | `16:9`, `9:16` or `3:4`. Independent of the video layout. |
| `--keyframes_only` | `true` skips MP4 encoding during a render. Default `false`. |
| `--reuse_video` | Local MP4 with matching duration and the intended picture, size and frame rate. Copies the existing video stream when remuxing audio. |
| `--tts` | `true` enables speech synthesis. Default `false`. Fill every scene’s narration first. |
| `--tts_provider`, `--tts_voice` | `edge-tts` (key-free scaffold default), `openai`, `elevenlabs` or `dashscope`. Voice override is optional. |
| `--bgm_style` | `none` (default) or `tech-pulse`. Music can play alone or duck under narration. |
| `--skill-version`, `--pptx_connector_mode` | Existing session client version override and native PowerPoint connector options (`fidelity`, `editable`). |

## Data flow · 数据流向

The exporter reads `--svg_file` offline. With `--session_id`, it reuses the existing ContextWeave session export and SVG download. Storyboard writing takes place in the host agent. Chromium captures frames and FFmpeg encodes on the host. The video exporter sends narration to the selected speech provider only on an explicit `--tts true` render. [External data consent](external-data-consent.md)

本机已有 SVG 时，先检查节点与边，再生成分镜初稿。宿主 Agent 按原文补写标题、节拍与口播，核对关键帧后编码 MP4。离线 HTML 和 SRT 只需 Python 标准库。传入会话 ID 时会从官方服务下载 SVG，启用配音时才联系所选语音服务。分镜、关键帧、封面和视频均由本机生成。
