# AI Media Processing Toolkit

**English** · [简体中文](README.zh-CN.md)

Use your AI agent to enhance images and videos, remove image watermarks or video subtitles, transcribe speech into subtitles, read on-screen text, blur faces, split videos by topic, or separate voices from background audio in a video.

## Installation

Choose one of the following commands. When prompted, select the AI agent you want to use.

**Install globally** to use the skill across projects on this computer. Run from any directory:

```sh
npx skills add gangbo/ai-media-kit-pro -g
```

**Install in the current project** to use the skill in a single project. Run from the project's root directory:

```sh
npx skills add gangbo/ai-media-kit-pro
```

## First use

Attach an image or video to your message, or paste a publicly accessible link to the file. Use the short name `amk` in your request and say what you want to do.

- **Upscale a photo:** “Use amk to double the dimensions of this photo. Show me the price first and wait for my confirmation.”
- **Transcribe a video:** “Use amk to turn the speech in this video into subtitles. Give me a quote first.”
- **Separate vocals from background audio:** “Use amk to separate the voices from the background audio in this video. Send me download links for both tracks.”

The agent shows you the price per image or a quote based on video duration. Once you confirm and pay through Alipay, processing begins. The agent returns links to the results when they are ready.

Payment requires an agent that can run the Alipay buyer CLI and load the accompanying payment skills. See [SKILL.md](SKILL.md) for the requirements.

## Updates

Run `npx skills check` to check for updates and `npx skills update ai-media-kit-pro` to update this skill. [View releases](https://github.com/gangbo/ai-media-kit-pro/releases)
