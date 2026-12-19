---
name: video-atoms-skill
slug: video-atoms-skill
displayName: 视频剪辑工具箱
version: "0.1.0"
summary: 42 个本地确定性视频原子工具，覆盖素材探查、抽帧、质检、裁切、拼接、烧字幕、水印、画幅/变速/淡入淡出/画中画、配音铺轨与转码压缩，可组合直出成片；不联网、不调模型、不改源文件。
license: MIT
homepage: https://github.com/zhenhuli/video-atoms-skill
tags:
  - 视频剪辑
  - 字幕
  - 水印
  - 转码
  - FFmpeg
description: 视频剪辑工具箱：把剪辑要用的探查、抽帧、质检、区间推导、裁切、单步成片、画幅重构、变速、文字叠加、淡入淡出、画中画、图片幻灯片、GIF、字幕重定时、响度归一和校验做成 42 个本地确定性原子工具。支持视频体检（黑帧、冻帧、白帧/模糊、抖动、硬切、转场、静音/削波、运动异常）、元信息探查、抽帧/缩略图/代表帧/拼图、转码压缩（可限目标体积、旋转/翻转）、音频与内嵌字幕提取（可保留原采样率/声道，SRT/ASS/ASR 解析）、统一证据合并、通用区间运算（并/交/差/补集/求间隔/过滤/合并/外扩/吸附）、按单个区间裁切或按 intervals.json 批量裁切（含合并清单）并用 cut.verify 校验、画幅重构（横转竖/改比例改尺寸/crop/pad/blur/去黑边/旋转/翻转）、变速（0.25–4 倍）、文字标题叠加（限时段/9 宫格/描边/底框）、淡入淡出（画/音）、画中画/分屏、多图幻灯片成片、视频转 GIF、字幕重定时与格式转换、响度或峰值归一，还能按顺序拼接多个视频、把 SRT/ASS 字幕烧进画面（可保留 ASS 原生样式）、叠加图片或文字水印（可限时段）、替换或混合音轨（可循环/淡入淡出/归一）、把多句配音按给定时间表或直接按顺序铺成一条音轨——不打开编辑器也能裁段→拼接→烧字幕→加水印/标题→变速/改画幅/淡入淡出/画中画→换音轨/调响度（逐句配音先铺轨）直出成片。全程本地运行、不联网、不调模型、不改源文件，产物可复现、可复核。当用户要剪口播去气口/停顿、剪掉静音、筛选候选片段、批量裁切、做视频素材质检、抽帧找封面、转码压缩、拼接视频、加字幕、加水印、加标题、横转竖/改比例、加速慢放、淡入淡出、画中画、图片做视频、视频转 GIF、改字幕时间、统一音量、换背景音乐、多句配音铺轨或直出成片时使用。
metadata:
  display_name: 视频剪辑工具箱
  display_description: 视频剪辑工具箱：42 个本地视频原子工具，覆盖素材探查、抽帧截图、视频质检（黑帧/冻帧/模糊/抖动/转场/静音）、转码压缩、字幕音频提取、区间运算、按区间裁切或批量裁切与校验、画幅重构（改比例/尺寸/去黑边/旋转/翻转）、变速、文字标题叠加、淡入淡出、画中画/分屏、多图幻灯片、视频转 GIF、字幕重定时、响度/峰值归一，以及拼接视频、烧录字幕（可保留 ASS 原生样式）、叠加限时段水印、替换或混合音轨、多句配音按时间表铺轨等单步成片能力，可直接直出成片。不联网、不调模型、不改源文件。
  version: "0.1.0"
  requires: "python>=3.11, ffmpeg, ffprobe, numpy, opencv-python-headless, Pillow"
---

# 视频剪辑工具箱（video-atoms-skill）

用本 Skill 完成视频探查、采样、转码、提取、检测、区间运算、裁切校验、通用处理（画幅重构/变速/文字叠加/淡入淡出/画中画/图片幻灯片/视频转 GIF/字幕重定时/响度归一/批量裁切）与单步成片（拼接/烧字幕/水印/换音轨/配音铺轨）。技术测量与媒体处理交给确定性脚本；语义判断与流程编排由你完成。

## 用户说法 → 调用哪个原子 → 产出什么文件

完整版（含更多长尾说法）见 `references/workflows.md`。

| 用户这么说 | 调用原子 | 产出文件 |
| --- | --- | --- |
| 看看视频信息 / 分辨率帧率 / 有没有音轨字幕 | `media.probe` | `probe.json`（可选） |
| 截几张图 / 抽帧 / 挑封面 / 拼预览图 | `media.frames`、`media.thumbnail`、`media.representative-frame`、`media.contact-sheet` | 帧图/封面/代表帧/拼图 + 对应 JSON |
| 压缩 / 转标准 mp4 / 出低清代理 | `media.transcode`、`media.proxy` | `normalized.mp4`、`proxy.mp4` |
| 提取音频 / 提取内嵌字幕 / ASR 结果标准化 | `media.audio-extract`、`media.subtitle-extract`、`media.subtitle-parse` | `audio.wav`、`subs.srt`、`transcript.json` |
| 视频体检 / 查黑帧、冻帧、模糊、抖动、转场、静音、运动 | `detect.run` 或 `detect.*` 单检 | `evidence.json` |
| 求句间停顿 / 挑问题区间 / 扣除问题区间 | `intervals.extract`、`intervals.calc` | `intervals.json` |
| 把 0:05–0:12 这段剪出来 | `media.extract-range` | `clip.mp4`（可选 `cut_manifest.json`） |
| 按一份区间列表一次剪出多段 / 批量裁段 | `media.extract-ranges` | `seg_000.mp4…` + `cut_manifest.json` |
| 横屏转竖屏 / 改比例改尺寸 / 上下黑边 / 旋转翻转 / 去黑边 | `media.reframe` | `reframed.mp4` |
| 加速 / 慢放 / 倍速（可保留或去掉声音） | `media.speed` | `fast.mp4` |
| 加标题 / 重点文字 / 带底框的说明文字（可限时段、9 宫格） | `media.text-overlay` | `titled.mp4` |
| 音量统一 / 响度归一 / 峰值归一 | `media.normalize-audio` | `normalized.mp4` 或 `normalized.wav` |
| 开头淡入 / 结尾淡出 / 黑场白场过渡 / 声音淡入淡出 | `media.fade` | `faded.mp4` |
| 画中画 / 分屏 / 角落放小窗视频或图片 | `media.pip` | `pip.mp4` |
| 几张图片按每张时长做成视频 / 加配乐图片幻灯片 | `media.slideshow` | `slideshow.mp4` |
| 视频转 GIF / 截一小段做成动图表情 | `media.gif` | `demo.gif` |
| 字幕整体提前或延后 / 字幕变速 / 改字幕时间轴 / SRT↔ASS↔JSON 互转 | `media.subtitle-retime` | `retimed.srt` / `.ass` / `.json` |
| 检查裁切/区间对不对 | `cut.verify`、`intervals.validate` | `verify.json` |
| 把几段视频按顺序拼起来 | `media.concat` | `merged.mp4`（可选 `concat_manifest.json`） |
| 把字幕烧进画面 / 硬字幕 / 保留 ASS 原样式 | `media.burn-subtitles`（`--style unified`/`native`） | `burned.mp4` |
| 加个水印 / 角标 / 台标 / 账号名（可只显示某时段） | `media.watermark`（`--range`） | `watermarked.mp4` |
| 换掉原声 / 配背景音乐 / 保留原声垫音乐 | `media.replace-audio`（`replace`/`mix`） | `final.mp4` |
| 把多句配音按给定时间点铺成一条音轨 / 字幕转配音后铺轨 | `media.audio-assemble` | `voice.wav`（PCM 16-bit 48kHz 立体声） |
| 删掉口播气口 / 剪掉静音 | `subtitle-parse` → `intervals.*` → 循环 `extract-range`（或 `extract-ranges`）→ `concat` | `final.mp4` |
| 不打开剪辑软件直接出成片 | `extract-range(s)` → `concat` → `burn-subtitles`/`subtitle-retime` → `watermark`/`text-overlay` → `reframe`/`speed`/`fade`/`pip`/`normalize-audio` → `replace-audio`（逐句配音先 `audio-assemble`；图片成片用 `slideshow`，动图用 `gif`） | `final.mp4` + 中间产物 |

## 常见流程覆盖

以下为高频场景的参考组合路径（非强制流程，按任务取用；详细示例见 `references/workflows.md` 组合 A–G）：

- **素材了解与入库整理**：`media.probe` → 抽帧/缩略图/代表帧/拼图 → `media.transcode`/`media.proxy` → `media.audio-extract`/`media.subtitle-extract`/`media.subtitle-parse`；产出 `probe.json`、帧图、标准 mp4、音频、字幕与句级 JSON。
- **视频质检与找问题区间**：`detect.run` 或 `detect.*` → `evidence.merge` → `intervals.extract`/`intervals.calc` → `intervals.validate`；产出 `evidence.json`、`intervals.json`。
- **口播/访谈去气口、剪静音**：`media.subtitle-parse` → `intervals.extract`/`intervals.calc`（gaps/filter/pad/merge）→ `media.extract-ranges`（或循环 `media.extract-range`）→ `media.concat`；可按需重写字幕并接 `media.burn-subtitles`，产出 `final.mp4`。
- **按时间点裁切与多段重组**：`media.extract-range`/`media.extract-ranges` → `cut.verify` → `media.concat`；产出片段、`cut_manifest.json`、`final.mp4`。
- **短视频包装与多平台适配**：`media.reframe`、`media.speed`、`media.text-overlay`、`media.fade`、`media.pip`、`media.normalize-audio`、`media.subtitle-retime` 按需串接；产出改画幅/变速/标题/淡变/画中画/响度统一/重定时字幕。
- **不经过编辑器直出成片**：`media.extract-range(s)` → `media.concat` → `media.burn-subtitles` → `media.watermark`/`media.text-overlay` → `media.reframe`/`media.speed`/`media.fade`/`media.pip`/`media.normalize-audio` → `media.replace-audio`（逐句配音先 `media.audio-assemble`）；产出 `final.mp4`。
- **换音轨、配乐与逐句配音**：`media.audio-extract` → `media.audio-assemble`（时间表或 `--sequential`）→ `media.replace-audio`（replace/mix，可循环/淡变/归一）；产出铺轨音频与 `final.mp4`。
- **图片成片与 GIF**：`media.slideshow`、`media.gif`；产出 `slideshow.mp4`、`demo.gif`。
- **外部编辑器协作前准备**：用 `media.probe`、抽帧、检测证据与精确裁切准备素材，再交外部编辑器做时间线、转场和精修；本 Skill 不生成工程或草稿文件。

## 开始前

1. 明确用户目标、源文件路径与期望输出位置。目标模糊（如“剪一下”“去掉废片”未说标准）时先询问或给保守默认并说明，不要擅自大范围删除或重排。
2. 首次使用或环境不确定时运行 `python scripts/run.py ops doctor`。缺失依赖时把 `hint` 中的安装建议交给用户，不要静默降级或伪造结果。
3. 需要查具体原子、参数、输出契约或错误码时读 `references/atoms.md`；需要对照表与组合流程示例时读 `references/workflows.md`；需要避坑时读 `references/pitfalls.md`。只加载当前任务需要的参考文件。
4. 不确定参数时优先采用默认大众化选项；当用户明确要求精确剪辑、局部检测或用指定模式时，显式覆盖默认参数；仍不确定时先询问用户。

## 执行流程

本 Skill 没有固定主流程，按任务选择原子即可：

1. **单能力直接调用**：只探查用 `media.probe`，只出代理用 `media.proxy`，只做单区间裁切用 `media.extract-range`、按区间列表批量裁切用 `media.extract-ranges`，只拼接/烧字幕/加水印/加标题/换音轨/调响度/改画幅/变速/淡入淡出/画中画/图片幻灯片/转 GIF/改字幕时间用对应的 `media.concat`/`media.burn-subtitles`/`media.watermark`/`media.text-overlay`/`media.replace-audio`/`media.normalize-audio`/`media.reframe`/`media.speed`/`media.fade`/`media.pip`/`media.slideshow`/`media.gif`/`media.subtitle-retime`，只按时间表铺配音用 `media.audio-assemble`（若只想按给定顺序首尾相接可加 `--sequential`）；不要为了单个能力先跑整条流水线。
2. **多步任务按路径组合**：原子之间只通过显式输入/输出路径和统一 JSON 契约衔接；上游产物（`probe`/`evidence`/`transcript`/`intervals`/`cut_manifest`/`concat_manifest` 等）只读且可复用，不依赖隐式状态或固定工作区。
3. **区分流拷贝与重编码**：默认 `media.extract-range` 的 `stream_copy` 面向“快速得到覆盖请求区间的片段”，可能按关键帧外扩；用户要求精确/按帧/卡点时显式使用 `--mode reencode`。需要留证时加 `--manifest`，需要验收时用 `cut.verify`。`media.concat` 默认 `auto`：输入参数一致时流拷贝、不一致时自动重编码并 warning；强制流拷贝用 `--mode stream_copy`，强制归一化用 `--mode reencode`。
4. **区分技术事实与语义决定**：检测与区间原子只产出事实和坐标，不决定“丢不丢/留哪些/怎么合成”；由你结合用户意图、读图、字幕与证据做取舍。
5. **检查每次输出**：读取 stdout 的一条 JSON 信封；成功时记录 `out`/`out_dir`/`summary`/`warnings`，失败时按 `code`、`message`、`hint`、`details` 修正参数或输入，不要忽略 warning（如 VFR 无帧号、无音轨、缺 CJK 字体、拼接自动重编码、区间吸附放弃）。
6. **校验与交付**：区间列表用 `intervals.validate` 校验，裁切产物按需用 `cut.verify` 校验；交付绝对路径、关键摘要、warnings 以及未验证项，不要粘贴整段大 JSON。

## 通用约定

- 统一入口：`python <SKILL>/scripts/run.py <group> <atom> ...`；用 `--help` 查参数，用 `--version` 查版本。
- 源文件永远只读；产物只写 `--out`/`--out-dir` 指定的新路径；目标已存在时必须显式 `--force` 才能覆盖。
- `--config <json>` 只接受 `references/atoms.md` 列出的配置键，仅对当次调用生效；非法键、类型或越界报 `CONFIG_INVALID`。
- stdout 只输出一条 JSON 信封：成功 `{ok, out, out_dir, summary, warnings[, data]}`；失败 `{ok:false, code, message, hint, details}`。

## 硬规则

1. **确定性测量与处理**：探查、采样、检测、区间运算、裁切、校验与单步成片只能由脚本完成；脚本内不调用 ASR/VLM/LLM、不联网；不得编造时间码、分数或测量值。
2. **证据不是决定**：检测结果不内置保留/剔除/合成策略；语义取舍由你或用户决定。
3. **边界清晰**：成片与通用处理只以单步原子提供（拼接、烧字幕、水印、文字叠加、淡入淡出、画中画、图片幻灯片、视频转 GIF、字幕重定时、音轨替换/混合、响度归一、配音铺轨、画幅重构、变速、批量裁切），多步成片由你按路径组合原子完成；不提供编辑器适配器、草稿读写、编辑时间线、静态预览页、语义分段原子、转场/特效或时间线式合成渲染，也不提供 TTS（配音在外部生成），这些交外部编辑器或上层流程。
4. **原子独立**：不把多步编排塞进脚本调用参数；需要批量裁切时可把 Agent 给定区间列表交 `media.extract-ranges` 机械执行（不做取舍）或循环调用单区间原语，并按需合并清单或逐条校验；语义取舍、画幅焦点、倍速、文案与时段、响度目标均由你或用户决定后作为参数传给原子。
5. **意图优先**：默认参数面向大众场景，Agent 按语义选择具体实施细节；流拷贝与重编码、检测项开关、区间取舍、水印位置/音量等关键选择不明确时先询问。
6. **可复现与安全**：不伪造验证；不存在/空文件/坏输入/越界区间按错误码处理；不修改、移动或删除用户源文件。

## 参考文件

- `references/atoms.md`：全部 42 个原子的命令、参数、输出契约、错误码、配置键与默认值。
- `references/workflows.md`：“用户说法 → 原子 → 产出文件”完整对照表、按意图选原子的决策指南、参考组合 A–G 与口播气口/直出成片示例（均为非强制流程）。
- `references/pitfalls.md`：常见误用、错误原因与正确做法速查。