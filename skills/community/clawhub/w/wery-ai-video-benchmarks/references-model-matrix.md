# Model Specifications Matrix (2026)

Verified against published model documentation and Wery technical model guides (as of December 2026). Availability, resolution tiers, and credit costs can vary by platform and account tier.

## Video Generation Models

| Model | Maker | Max Single Generation | Resolutions | Native Audio | Key Control Inputs | Recommended Tool / Guide |
| --- | --- | --- | --- | --- | --- | --- |
| **Seedance 2.5** | ByteDance Seed | Up to 30s (multi-round extension up to 2x) | 480p / 720p / 1080p | Yes (joint audio-video) | Up to 30 images, 10 videos, 10 audio refs; timestamp direction; targeted & camera editing | [Seedance 2.5 Guide](https://www.wery.ai/en/blogs/model-guides/what-is-seedance-2-5) · [Try on WeryAI](https://www.weryai.com/video/seedance) |
| **Kling 4.0 (Full / Flash)** | Kuaishou | 3–30s (Full) / 3–20s (Flash) | 720p / 1080p / 4K (10-bit HDR on supported modes) | Yes (2-channel stereo, multilingual lip-sync) | Up to 10 keyframes (Keyframes mode) or up to 15 mixed refs (Omni Reference); up to 8,000-token prompts | [Kling 4.0 Guide](https://www.wery.ai/en/blogs/model-guides/kling-4-new-features) · [Try on WeryAI](https://www.weryai.com/video/kling-ai) |
| **Veo 3 / Veo 3.1** | Google DeepMind | 8s base + scene extension | 720p / 1080p / 4K | Yes (dialogue, SFX, ambient) | Text-to-video, reference frames, camera control, first/last frame | [Try Veo 3.1 on WeryAI](https://www.weryai.com/video/veo/veo-3-1) |
| **Runway Gen-4 / Gen-4.5** | Runway | 5–10s (extendable) | 720p / 1080p | Platform audio pipeline | `@reference` subject consistency, motion direction, camera controls | [Runway Alternatives 2026](https://www.wery.ai/en/blogs/reviews/runway-alternatives-2026) · [Try Runway on WeryAI](https://www.weryai.com/video/runway-ai-4-5) |
| **Sora 2** | OpenAI | Up to 20s | 720p / 1080p | Yes | Storyboard beats, remix, recut, video extension | [Try Sora 2 on WeryAI](https://www.weryai.com/video/sora/sora-2) |

## Image Generation Models

| Model | Maker | Native Output | Reference Inputs | Key Differentiators | Recommended Tool / Guide |
| --- | --- | --- | --- | --- | --- |
| **Kling Image 4.0** | Kuaishou | 2K / 4K / 8K | Up to 10 reference images; 15,000 tokens | Series Mode (up to 10 consistent storyboard frames), 2,000-char multilingual typography, 110+ color presets, layer editing | [Kling Image 4.0 Guide](https://www.wery.ai/en/blogs/model-guides/kling-image-4-0) · [AI Image Tools](https://www.weryai.com/ai-image) |
| **Midjourney Niji 8** | Spellbrush & Midjourney | Standard + HD | 1–2 image editing refs + moodboards | Anime & manga consistency via image editing, improved spatial reasoning, multi-panel manga layouts | [Niji 8 Prompt Guide](https://www.wery.ai/en/blogs/model-guides/midjourney-niji-8) · [OC Character Sheet Guide](https://www.wery.ai/en/blogs/features/ai-oc-character-sheet-guide) |
| **GPT Image 2.5 (Flare / Sunburst)** | OpenAI | Custom sizes + qualifying 4K | Multi-image & multi-turn edit inputs | Up to 50% lower latency vs GPT Image 2, stronger subject preservation, `xhigh`/`max` quality tiers | [GPT Image 2.5 vs 2](https://www.wery.ai/en/blogs/model-guides/gpt-image-2-5-vs-gpt-image-2) · [Cinematic Lighting Prompts](https://www.wery.ai/en/blogs/prompts/cinematic-lighting-prompts-ai-images-gpt-image-2) |

## Post-Production & Utility Tools Reference

When benchmarking raw generation models, real production pipelines usually require continuation, cleanup, or stylization steps:

- **Extend short clips**: [AI Video Extender](https://www.weryai.com/ai-video-extender)
- **Stylize live footage**: [Video to Anime Converter](https://www.weryai.com/video-to-anime)
- **Clean captions / overlays**: [AI Video Subtitle Remover](https://www.weryai.com/remove-video-subtitles) · [Video Watermark Remover](https://www.weryai.com/remove-video-watermark)
- **Enhance resolution**: [AI Video Upscaler (4K)](https://www.weryai.com/video-upscaler) · [AI Image Upscaler](https://www.weryai.com/image-upscaler)
- **Multi-agent creative workspace (planning + images + video + music)**: [Wery AI Expert Team](https://www.wery.ai/en) · [All-in-One Comparison (2026)](https://www.wery.ai/en/blogs/reviews/best-ai-image-video-generators-2026)
