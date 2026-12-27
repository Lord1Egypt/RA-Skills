# ComfyUI Workflow Reference

This file is the workflow-selection reference for Agents using the ComfyUI skill. Keep `SKILL.md` short; load this file when a task depends on workflow-specific inputs, size behavior, or capability boundaries.

## Table of Contents

- [Workflow Selection](#workflow-selection)
- [MiniMax H3 via Mie Tela V2](#minimax-h3-via-mie-tela-v2)
- [Capability Boundaries](#capability-boundaries)
- [Input and Size Mapping](#input-and-size-mapping)
- [Common Commands](#common-commands)
- [Aspect Ratio Guidance](#aspect-ratio-guidance)
- [Model and Node Requirements](#model-and-node-requirements)

## Workflow Selection

| User intent | `workflow_id` | Capability | Key rule |
|-------------|---------------|------------|----------|
| Portraits and people photography from text | `z_image_turbo` | `text_to_image` | Preferred for people, including photoreal portraits. |
| General images from text | `minimax_h3_image` | `text_to_image` | Default for non-portrait prompts without a specialist match. |
| Generate a poster or image with embedded text | `qwen_image_2512_4step` | `text_to_image` | Excels at text-in-image (Chinese/English characters, posters). Supports `--width` and `--height`; default `512x768`; good HD preset is `704x1280`. |
| Anime / manga / illustration image | `anima_turbo` | `text_to_image` | Clean lines, saturated color, stylized cartoon/anime look. Supports `--width`/`--height`; default `1024x1024`. |
| Artistic / painterly / concept-art / product-visualization image | `krea2_turbo` | `text_to_image` | Photorealistic but artistic rather than plain photoreal; concept art and product visualization. Supports `--width`/`--height`; default `1024x1024`. |
| Reference pictures for generation | `minimax_h3_image_ref` | `image_to_image` | Upload 1–9 pictures in order. |
| Vision-only reference without upload | `z_image_turbo` after Agent vision | `reference_to_image` | Reference image is not uploaded to ComfyUI; Agent turns image + user intent into one English prompt. |
| Edit a provided image | `minimax_h3_image_edit` | `image_to_image` | Include a source with `--image`, including for portraits. |
| Mask / cut out an object by describing it | `sam3_mat_image` | `image_to_image` | Text-driven segmentation: `--image` + `-p "object to mask"` (e.g. "the cat"). No manual box-clicking. |
| Face / expression transfer (photo + driving video) | `liveportrait` | `image_to_video` | `--image` (reference face) + `--video` (driving video); no text prompt. Output is MP4. |
| Text prompt to MP4 video | `minimax_h3_tela_t2v` | `text_to_video` | Defaults to 960×544 and 124 frames. |
| Image + prompt to MP4 video | `minimax_h3_tela_i2v` | `image_to_video` | For literal first frames. See the [Tela table](#minimax-h3-via-mie-tela-v2) for endpoints and reference media. |
| Music / instrumental / song-style MP3 | `ace_step_15_music` | `text_to_music` | Use `--prompt` / `-p` as tags; do not use TTS flags. |
| Spoken voice synthesis | `qwen3_tts` | `text_to_speech` | Use `--speech-text` and `--instruct`; do not pass positional prompt. |
| Voice cloning (from a reference sample) | `qwen3_tts_clone` | `text_to_speech` | `-p` (new text) + `--text-input "ref_text=..."` (text spoken in the reference) + `--audio` (reference voice). Similarity drops if ref_text mismatches the sample. |

## Workflow Selection Guidance

The Agent should be the primary decision-maker for workflow choice. Built-in defaults are fallback options and can be overridden by a stronger semantic match among registered workflows.

### `z_image_turbo`
- **Best for**: portraits and people photography from text
- **Prefer when**: the user asks for headshots, people or portrait photography
- **Avoid when**: the user wants posters, banners, embedded text, or marketing layout
- **Agent note**: apply this preference to text generation only. Portrait editing and video use H3

### `qwen_image_2512_4step`
- **Best for**: posters, banners, title-heavy images, text-in-image tasks
- **Prefer when**: the user asks for 海报 / 宣传图 / banner / 标题 / 带字图片
- **Avoid when**: the user only wants a standard photo-like image with no text composition requirement
- **Agent note**: prefer this over the default T2I workflow when text rendering or poster-style layout is important

### `anima_turbo`
- **Best for**: anime / manga / illustration style images
- **Prefer when**: the user asks for 动漫 / 插画 / 二次元 / anime / manga / cartoon style — clean lines and saturated color
- **Avoid when**: the user wants photoreal (use `z_image_turbo`) or embedded text (use `qwen_image_2512_4step`)
- **Agent note**: maps prompt/negative_prompt to CLIP Text Encode; default square `1024x1024`. Anime quality boosters (masterpiece, best quality, score_7_up) work well.

### `krea2_turbo`
- **Best for**: photorealistic but artistic / painterly images, concept art and product visualization, stylized realism that is neither pure anime nor plain photoreal
- **Prefer when**: the user asks for 写实/艺术/概念设计/产品图 style images that lean artistic rather than plain photoreal or anime
- **Avoid when**: the user wants anime / manga styles (use `anima_turbo`), photoreal portraits (use `z_image_turbo`), or images with embedded text (use `qwen_image_2512_4step`)
- **Agent note**: the prompt maps to a dedicated user-prompt node, not CLIP Text Encode; the workflow's own optional enhance chain is left untouched. No negative prompt role.

### `klein_edit`
- **Best for**: editing a provided input image while preserving pose/structure
- **Prefer when**: the user asks for Klein or chooses it as a fallback for H3 Image editing
- **Avoid when**: the user only provides text and wants a new image from scratch
- **Agent note**: requires `--image input_image=...` and does not support CLI width/height

### `sam3_mat_image`
- **Best for**: text-driven image segmentation / matting (mask an object by describing it)
- **Prefer when**: the user asks to 抠图/cut out/isolate/mask an object, or remove a background, by naming the target ("the red car", "a person")
- **Avoid when**: the user wants to edit content (use `klein_edit`) or video matting
- **Agent note**: `-p` is the object description to segment (not a creative prompt). Requires `--image`.

### `liveportrait`
- **Best for**: face / expression / pose transfer from a driving video onto a reference face photo
- **Prefer when**: the user provides a face photo + a driving video and wants the photo to mimic the video's expression/pose (lip-sync, talking head, vtuber-style)
- **Avoid when**: the user wants full-body motion transfer or text-to-video
- **Agent note**: requires `--image` (face) + `--video` (driving video); no text prompt. Output is MP4.

### `ltx_23_t2v_distill`
- **Best for**: text-to-video generation
- **Prefer when**: the user requests LTX or chooses it as a fallback for H3 Tela
- **Avoid when**: the user provides an input image (use I2V)
- **Agent note**: width/height are supported when provided together

### `ltx_23_i2v_distilled`
- **Best for**: image-to-video generation from a provided image
- **Prefer when**: the user requests LTX or needs the video dimensions to follow the input
- **Avoid when**: the user only provides text (use T2V)
- **Agent note**: output resolution follows input image; do not pass width/height

### `ace_step_15_music`
- **Best for**: music/audio generation (MP3)
- **Prefer when**: the user asks for music, instrumental tracks, songs, or background scoring
- **Avoid when**: the user wants spoken narration (use TTS)
- **Agent note**: treat the prompt as tags; do not use TTS flags or width/height

### `qwen3_tts`
- **Best for**: text-to-speech voice synthesis (MP3)
- **Prefer when**: the user wants spoken audio with a voice/style instruction
- **Avoid when**: the user wants music generation (use Ace Step) or to clone a specific voice (use `qwen3_tts_clone`)
- **Agent note**: require `--speech-text` and `--instruct`; no positional prompt

### `qwen3_tts_clone`
- **Best for**: cloning a specific voice from a short reference sample
- **Prefer when**: the user provides a reference voice clip and wants new text spoken in that voice
- **Avoid when**: the user wants generic TTS without a reference (use `qwen3_tts`)
- **Agent note**: `-p` is the new text to speak; `--text-input "ref_text=..."` is the text actually spoken in the reference audio; `--audio` is the reference clip. Similarity drops if `ref_text` mismatches the sample.

## MiniMax H3 via Mie Tela V2

Prefer these workflows for general non-portrait images, image edits, picture references and video. For portraits from text prefer `z_image_turbo`. Honor explicit workflow requests. All require a prompt. Use `comfyui-skill generate --workflow ID --preflight` first. The server needs [ComfyUI-Mie-Tela](https://github.com/MieMieeeee/ComfyUI-Mie-Tela), a working Tela runtime and the weights named in the graph. Preflight checks nodes and weight paths. It cannot verify the GPU runtime.

| Intent | Workflow ID | Media arguments |
|---|---|---|
| Text to video | `minimax_h3_tela_t2v` | None |
| Animate a literal opening frame | `minimax_h3_tela_i2v` | `--image start.png` |
| Fix both endpoints | `minimax_h3_tela_fl2v` | `--image first_frame=start.png --image last_frame=end.png` |
| Guide identity or style with pictures | `minimax_h3_tela_r2v` | `--image subject.png` (1–9 pictures) |
| Guide motion with a video | `minimax_h3_tela_v2v` | `--video motion.mp4` and refer to `<Video 1>` |
| H3 Image from text | `minimax_h3_image` | None |
| Edit one source picture | `minimax_h3_image_edit` | `--image source.png` and describe what to preserve in `<Picture 1>` |
| Compose with reference pictures | `minimax_h3_image_ref` | `--image subject.png --image scene.png` (1–9 pictures) |

Repeat `--image` in prompt order for picture references. The first picture is `<Picture 1>`. Each reference is resized to about one megapixel before conditioning. These workflows upload the pictures. The separate vision-only `reference_to_image` mode below keeps them local.

Video defaults to 960×544, fixed at 124 frames and 24 fps (about 5.17 seconds), with audio in MP4. FL2VA and Ref2VA use matching Pika LoRAs and six steps. H3 Image uses 2048×2048, LCM, automatic steps and an 8 GB Tela budget. To change aspect ratio, set both dimensions to multiples of 32. For edits, match the source aspect ratio.

The bundled INT8 graphs use the `MiniMax-H3/` subdirectory for video checkpoints, Qwen3-VL 32B, video/audio VAEs and Pika LoRAs within their respective model folders. H3 Image uses the H3 Image checkpoint and 2D VAE at the roots of `diffusion_models` and `vae`. Picture conditioning also needs the video VAE. Keep subfolders intact on the server.

```bash
comfyui-skill generate -w minimax_h3_tela_t2v -p "A paper boat drifts under a bridge. Low tracking shot, water lapping."
comfyui-skill generate -w minimax_h3_image_ref --image cup.png --image desk.png -p "Place the cup from <Picture 1> on the desk in <Picture 2>."
```

## Capability Boundaries

`text_to_image` writes a positive prompt, optional dimensions, and a random seed into a registered T2I workflow. Negative prompt behavior remains in workflow config. Use `z_image_turbo` for portraits and `minimax_h3_image` for general images. `qwen_image_2512_4step` excels at posters and images with embedded text (Chinese/English characters, typography).

`reference_to_image` is Agent vision plus T2I. The Agent must inspect the reference image, read `references/prompt_enhancement/reference_to_image.md`, create a single English prompt, then call a T2I workflow. It preserves semantic and stylistic direction only; it does not guarantee exact face, pose, camera angle, clothing, layout, or background fidelity.

`image_to_image` uploads the user's local image to ComfyUI and binds it to the configured image node. Use it when the user asks to edit, preserve structure, change clothing/background/style, or otherwise operate on the actual provided pixels.

The preferred `text_to_video` workflow is `minimax_h3_tela_t2v`. For `ltx_23_t2v_distill`, width and height map to its `EmptyImage` node and drive the LTX latent size through `GetImageSize`. Tela video maps dimensions to `EmptyMiniMaxH3LatentAV`.

`image_to_video` is not one command shape. `ltx_23_i2v_distilled` uploads one image with `--image` plus a motion prompt; the workflow reads that image's size with `GetImageSize`, and export resolution follows it. `liveportrait` uploads a face photo with `--image` and a driving video with `--video`, and takes no text prompt. Do not choose these flags from the capability name.

`text_to_music` uses Ace Step and outputs MP3. The prompt acts like music tags: genre, mood, instrumentation, tempo, vocal/instrumental hints, and structure. It is not text-to-speech.

`text_to_speech` is not one command shape. `qwen3_tts` is Qwen3-TTS VoiceDesign: `--speech-text` plus `--instruct`, and no positional prompt. `qwen3_tts_clone` speaks new text in a sample voice: `-p` for the new text, `--text-input "ref_text=..."` for the words spoken in the sample, and `--audio` for the sample. It is not music generation.

## Input and Size Mapping

| Capability | Agent/user input | ComfyUI/executor mapping |
|------------|------------------|--------------------------|
| `text_to_image` | User description, enhanced to one positive English prompt; optional explicit aspect/size | Positive prompt; optional `width`/`height`; random seed |
| `reference_to_image` | Reference image + short user intent | Agent vision produces prompt; reference image is not sent to ComfyUI |
| `image_to_image` | Local image path + edit instruction | Upload and bind `input_image`; positive prompt; random seed |
| `text_to_video` | Shot, camera, subject, motion, style | Positive/negative prompt; `EmptyImage` width/height; MP4 output |
| `image_to_video` | LTX: image + motion prompt. LivePortrait: face photo + driving video, no prompt | LTX uploads `input_image` and writes the prompt; size follows the image. `liveportrait` uploads `input_image` and `input_video` |
| `text_to_music` | Music tags / arrangement description | Writes prompt into Ace Step tags; MP3 output |
| `text_to_speech` | VoiceDesign: spoken script + voice instruction. Clone: new text + reference transcript + reference audio | `qwen3_tts` writes `speech_text` and `instruct`. `qwen3_tts_clone` writes `prompt` and `ref_text` and uploads `input_audio` |

Width/height are valid only when all of these are true:

- The workflow config has both `width` and `height` in `node_mapping`.
- The workflow does not use `size_strategy: "workflow_managed"`.
- Both values are provided together.

When any of these is not satisfied, the CLI returns `INVALID_PARAM` instead of ignoring the flag. This is the same on the synchronous path and on `--submit`; a workflow with no `width`/`height` mapping never silently accepts `--width`/`--height`.

Do not pass `--width`/`--height` to `klein_edit`, `ltx_23_i2v_distilled`, `sam3_mat_image`, `liveportrait`, `ace_step_15_music`, `qwen3_tts`, or `qwen3_tts_clone`.

Registered defaults:

| Workflow | Default size behavior |
|----------|-----------------------|
| H3 Image workflows | `2048x2048` by default, multiples of 32 |
| H3 Tela video workflows | `960x544` by default, multiples of 32 |
| `z_image_turbo` | `832x1280` unless overridden with paired width/height |
| `qwen_image_2512_4step` | `512x768` unless overridden with paired width/height |
| `anima_turbo` | `1024x1024` unless overridden with paired width/height |
| `krea2_turbo` | `1024x1024` unless overridden with paired width/height |
| `ltx_23_t2v_distill` | `768x512` unless overridden with paired width/height |
| `klein_edit` | `workflow_managed`; no CLI dimensions |
| `ltx_23_i2v_distilled` | Upload image size; no CLI dimensions |
| `sam3_mat_image` | Mask follows the input image; no CLI dimensions |
| `liveportrait` | Output size follows the face photo and driving video; no CLI dimensions |
| Audio workflows | No image dimensions |

`resolution_presets` and `default_resolution` in config are Agent-facing metadata. Runtime still follows `node_mapping` defaults plus CLI overrides.

## Common Commands

Default T2I:

```bash
uv run --no-sync python -m comfyui generate -p "Photorealistic portrait of a tabby cat by a rain-streaked window, golden hour"
```

Qwen Image 2512:

```bash
uv run --no-sync python -m comfyui generate --workflow qwen_image_2512_4step --width 704 --height 1280 -p "English prompt, detailed scene"
```

Anime / illustration (Anima):

```bash
uv run --no-sync python -m comfyui generate --workflow anima_turbo -p "masterpiece, best quality, 1girl, blue hair, green eyes, white dress, cherry blossoms, soft lighting"
```

Artistic / concept art (Krea-2):

```bash
uv run --no-sync python -m comfyui generate --workflow krea2_turbo -p "a sleek concept car in a neon-lit studio, cinematic lighting, reflective surfaces"
```

Image edit:

```bash
uv run --no-sync python -m comfyui generate --workflow klein_edit --image input_image=photo.png -p "Change only the jacket to a tailored charcoal business suit, preserve pose and face"
```

Text-driven matting (SAM3):

```bash
uv run --no-sync python -m comfyui generate --workflow sam3_mat_image --image photo.png -p "the cat"
```

Face/expression transfer (LivePortrait):

```bash
uv run --no-sync python -m comfyui generate --workflow liveportrait --image face.png --video driving.mp4
```

Text-to-video:

```bash
uv run --no-sync python -m comfyui generate --workflow ltx_23_t2v_distill --width 1280 --height 704 -p "Cinematic shot of waves at sunset, slow pan, natural motion"
```

Image-to-video:

```bash
uv run --no-sync python -m comfyui generate --workflow ltx_23_i2v_distilled --image input_image=photo.png -p "Subtle camera drift, soft daylight, preserve the subject"
```

Text-to-music:

```bash
uv run --no-sync python -m comfyui generate --workflow ace_step_15_music -p "Epic orchestral trailer, rising brass, thunderous percussion, minor key"
```

Text-to-speech:

```bash
uv run --no-sync python -m comfyui generate --workflow qwen3_tts --speech-text "你好，这是一段测试语音。" --instruct "温柔清晰的女声，语速适中。"
```

Voice cloning (Qwen3-TTS VoiceClone):

```bash
uv run --no-sync python -m comfyui generate --workflow qwen3_tts_clone -p "你好，这是用克隆音色念的新文本。" --text-input "ref_text=参考音频里实际念的原话" --audio sample.mp3
```

## Aspect Ratio Guidance

If the user asks for multiple aspect ratios, run the workflow multiple times. One CLI invocation uses one width/height pair for all prompts in that invocation.

| Intent | Example |
|--------|---------|
| Square image | `--width 1024 --height 1024` |
| Landscape image | `--width 1280 --height 832` |
| Portrait image | `--width 832 --height 1280` |
| Landscape LTX video HD | `--width 1280 --height 704` |
| Landscape LTX video FHD | `--width 1920 --height 1088` |

For `ltx_23_i2v_distilled`, output aspect ratio follows the uploaded image. To make square/landscape/portrait variants, provide different input images or adjust the workflow.

## Model and Node Requirements

Required model/node details live in [workflow_nodes.md](workflow_nodes.md). If generation returns `NO_OUTPUT`, or ComfyUI UI shows red nodes, check that reference first.
