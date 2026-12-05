# ContextWeave Scientific Figure & Video

Turn a paper abstract, methods section or research outline into an editable figure. The host agent selects one of 14 scientific templates and preserves the relationships stated in the source. It can also turn a structured SVG you already have into a narrated or silent walkthrough. Skill version **1.8.1**. [Authoring and routing instructions](SKILL.md)

| Export format | Deliverable | Editing or playback |
| --- | --- | --- |
| SVG | `.svg` | Vector artwork with addressable nodes, edge labels and annotations for papers or local animation. |
| Native PowerPoint | `.pptx` | Edit labels, shapes and connectors in slides. Verify connector attachment in the exported file. |
| Native Visio | `.vsdx` | Edit the native diagram in Visio. |
| Local host-rendered video | `.mp4`, offline HTML, `.srt` | Present the mechanism as an animation, explore it by chapter or import synchronized captions. MP4 export also supplies a cover, keyframes and a contact sheet. |

## Install

Choose either installer. Node is the only required binary for the core skill.

```sh
npx skills add qhyw99/contextweave --skill contextweave-scientific-figure
clawhub install contextweave-scientific-figure
```

## Choose a scientific template

| Cards | Figures |
| --- | --- |
| SF-01–05 | Intracellular mechanisms, signaling, tissue progression, cell interactions and molecular branching |
| SF-06–10 | Materials and devices, catalytic interfaces, experimental or cohort workflows, controlled comparisons and graphical abstracts |
| SF-11–14 | Single-cell and multi-omics workflows, drug delivery, neural circuits and AI for Science |

Physical scenes negotiate the scientific hybrid-plate service. Experimental timelines, omics pipelines and algorithm diagrams use the structural route. Both types retain their SVG node and edge IDs for local animation. [Template catalog](references/templates/catalog.json) · [Scientific layout contract](references/ops/scientific-layout.md)

## Animate an existing SVG

Run these commands from the installed skill directory. The first creates an editable draft, a playable offline HTML file and subtitles using Python 3.10+ and its standard library. Ask the host agent to edit the draft against the figure. The second command renders that storyboard at 1920 × 1080.

```sh
node scripts/export_session_asset.cjs --svg_file figure.svg --format mp4 --output_name figure --output_dir motion --platform_preset x-16x9
node scripts/export_session_asset.cjs --svg_file figure.svg --storyboard_file motion/figure.motion.json --format mp4 --output_name figure --output_dir motion --platform_preset x-16x9
```

MP4 and PNG keyframes use local Python, Pillow, Playwright, Chromium or Edge, and FFmpeg. Check the host first. The pip command supplies FFmpeg for hosts that need it. Install Playwright Chromium if the host has no supported browser.

```sh
node scripts/export_session_asset.cjs --video_stage check
python -m pip install playwright pillow imageio-ffmpeg
python -m playwright install chromium
```

Storyboarding uses the host agent's own LLM. The player, keyframes, audio mixing and video encoding run locally with zero ContextWeave video-generation requests. With `--session_id` the existing export service supplies the SVG. With `--svg_file` the exporter reads it from disk. Passing `--tts true` sends narration to the selected speech provider. [Video workflow and options](references/ops/local-video-export.md) · [Storyboard schema](references/video-storyboard-schema.md)

## 中文简介

科研配图与动画技能覆盖 14 类跨学科模板，导出 SVG、原生 PPTX、原生 Visio 和本机动画视频。需要新图时，将原文与图意交给宿主 Agent。首次连接官方绘图服务前按任务说明数据用途并取得授权。[外部数据传输与授权](references/ops/external-data-consent.md)

已有 SVG 时，运行上方命令生成分镜初稿，由宿主 Agent 根据图中节点、边和证据补写标题、节拍与口播。Python 标准库即可生成离线 HTML 与 SRT。需要 MP4 时再安装本机渲染依赖，可先验收关键帧，再编码成片。[本机视频指南](references/ops/local-video-export.md) · [科研视觉自检](references/scientific-qa-and-palettes.md)

欢迎提交新的图型需求或模板卡。请附公开构图描述和脱敏研究文本，已有蓝图可参照模板卡的七段结构编写。[领域知识包](references/domain-knowledge-pack.md) · [模板目录](references/templates/catalog.json)
