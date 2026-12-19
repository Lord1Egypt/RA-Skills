# 工作流与组合示例

本文件提供“用户说法 → 调用哪个原子 → 产出什么文件”的速查对照，以及按意图选择原子与组合流程的参考示例。它们是**非强制流程**：按任务只用其中一个原子、跳过步骤或自行编排即可。完整参数与输出契约查 `references/atoms.md`；常见误用查 `references/pitfalls.md`。

## 目录

- [1. 用户说法 → 调用哪个原子 → 产出什么文件](#1-用户说法--调用哪个原子--产出什么文件)
- [2. 按意图选择原子](#2-按意图选择原子)
- [3. 单原子独立调用](#3-单原子独立调用)
- [4. 参考组合 A：元信息与采样](#4-参考组合-a元信息与采样)
- [5. 参考组合 B：入库前整理](#5-参考组合-b入库前整理)
- [6. 参考组合 C：检测与证据](#6-参考组合-c检测与证据)
- [7. 参考组合 D：口播切气口（自由组合）](#7-参考组合-d口播切气口自由组合)
- [8. 参考组合 E：多段裁切与校验](#8-参考组合-e多段裁切与校验)
- [9. 参考组合 F：外部编辑器协作](#9-参考组合-f外部编辑器协作)
- [10. 参考组合 G：不经过编辑器直出成片](#10-参考组合-g不经过编辑器直出成片)
- [11. 参数与不确定意图](#11-参数与不确定意图)

## 1. 用户说法 → 调用哪个原子 → 产出什么文件

| 用户这么说 | 调用原子 | 产出文件 |
| --- | --- | --- |
| “看看这个视频什么情况 / 分辨率帧率多少 / 有没有音轨字幕” | `media.probe` | `probe.json`（可选 `--out`；不传则读 stdout） |
| “这几秒画面亮不亮、糊不糊” | `media.inspect` | `inspect.json`（可选） |
| “截几张图看看 / 每隔 2 秒抽一帧” | `media.frames` | `frames/f_001.jpg…` + `frames.json` |
| “给我挑张封面 / 出一张缩略图” | `media.thumbnail`、`media.representative-frame` | `cover.jpg`；`rep_01.jpg…` + `representative.json` |
| “拼一张预览图 / 分镜图” | `media.contact-sheet` | `contact_01.jpg…` + `index.json` |
| “压缩一下 / 转成标准 mp4 / 降到 1080p” | `media.transcode` | `normalized.mp4` |
| “做个低清代理 / 小文件预览版” | `media.proxy` | `proxy.mp4` |
| “把声音单独提出来” | `media.audio-extract` | `audio.wav` |
| “把视频里的字幕扒出来” | `media.subtitle-extract` | `subs.srt` 或 `subs.ass`（无内嵌字幕报 `INPUT_INVALID` 并提示侧车字幕） |
| “把 ASR/SRT 整理成句级 JSON” | `media.subtitle-parse` | `transcript.json` |
| “给视频做个全项体检 / 查黑帧、冻帧、模糊、抖动、转场、静音” | `detect.run`（或单个 `detect.*`） | `evidence.json` |
| “把几次检测结果合在一起” | `evidence.merge` | 合并后的 `evidence.json` |
| “把问题区间挑出来 / 求句间停顿 / 扣掉黑帧段” | `intervals.extract`、`intervals.calc` | `intervals.json` |
| “检查这份区间列表对不对” | `intervals.validate` | `verify.json`（可选） |
| “把 0:05 到 0:12 这段剪出来” | `media.extract-range` | `clip.mp4`（可选 `cut_manifest.json`） |
| “按这份区间列表一次剪出多段 / 批量裁段” | `media.extract-ranges` | `seg_000.mp4…` + `cut_manifest.json` |
| “横屏转竖屏 / 改比例改尺寸 / 上下加黑边 / 旋转翻转 / 去掉视频黑边” | `media.reframe` | `reframed.mp4` |
| “加速 / 慢放 / 倍速播放（保留或去掉声音）” | `media.speed` | `fast.mp4` |
| “在画面里加标题 / 重点文字 / 带底框的说明文字（可限时段、9 宫格）” | `media.text-overlay` | `titled.mp4` |
| “把音量统一 / 响度调到 -16 / 峰值归一” | `media.normalize-audio` | `normalized.mp4` 或 `normalized.wav` |
| “开头淡入 / 结尾淡出 / 黑场或白场过渡 / 声音淡入淡出” | `media.fade` | `faded.mp4` |
| “画中画 / 分屏 / 角落小窗放视频或图片” | `media.pip` | `pip.mp4` |
| “几张图片按每张时长做成视频 / 配乐图片幻灯片” | `media.slideshow` | `slideshow.mp4` |
| “转成 GIF / 截一小段做动图表情” | `media.gif` | `demo.gif` |
| “字幕整体提前/延后 / 字幕变速 / 改字幕时间轴 / 字幕格式互转” | `media.subtitle-retime` | `retimed.srt` / `.ass` / `.json` |
| “检查裁出来的片段对不对” | `cut.verify` | `verify.json`（可选） |
| “把几段视频接在一起 / 按顺序拼接” | `media.concat` | `merged.mp4`（可选 `concat_manifest.json`） |
| “把字幕烧进画面 / 要硬字幕 / 保留 ASS 原样式” | `media.burn-subtitles`（`--style unified` / `native`） | `burned.mp4` |
| “加个水印 / 角标 / 台标 / 账号名（只显示前几秒）” | `media.watermark`（可用 `--range`） | `watermarked.mp4` |
| “换掉原声 / 配个背景音乐 / 保留原声再垫音乐” | `media.replace-audio`（`--mode replace` / `mix`） | `final.mp4` |
| “把多句配音按时间点铺成一条音轨 / 字幕转配音后铺到画面上” | `media.audio-assemble` | `voice.wav`（PCM 16-bit 48kHz 立体声） |
| “把多段配音按顺序直接首尾相接 / 不用写每句起始时间” | `media.audio-assemble --sequential` | `voice.wav` |
| “压到指定体积 / 文件太大控制在 xx MB / 旋转视频 / 水平或垂直翻转” | `media.transcode` | `out.mp4` |
| “提取原音质音频 / 保留原始采样率和立体声” | `media.audio-extract --format original [--channels stereo]` | `audio.wav` |
| “背景音乐循环铺满 / 配乐淡入淡出 / 配乐统一音量再换上” | `media.replace-audio --loop --fade-in/--fade-out --normalize` | `out.mp4` |
| “删掉口播里的停顿气口 / 静音剪掉” | `subtitle-parse` → `intervals.*` → `extract-ranges`（或循环 `extract-range`）→ `concat` | `transcript.json` → `intervals.json` → `clips/seg_000.mp4…` → `final.mp4` |
| “多段重组成新片” | `media.extract-ranges` + `media.concat` | 各段 `seg_000.mp4…` + `cut_manifest.json` + `final.mp4` |
| “不经过剪辑软件直接出成片 / 帮我直出” | `extract-range(s)` → `concat` → `burn-subtitles`/`subtitle-retime` → `watermark`/`text-overlay` → `reframe`/`speed`/`fade`/`pip`/`normalize-audio` → `replace-audio`（按需取用；图片成片用 `slideshow`，动图用 `gif`） | `final.mp4`（+ 中间产物与 manifest） |

## 2. 按意图选择原子

先判断用户真正要的是哪类结果，再选原子，不要默认跑整条流水线：

| 用户意图 | 首选原子 | 需要时追加 |
| --- | --- | --- |
| 查看媒体信息/是否 VFR/旋转/有无音轨字幕 | `media.probe` | `media.inspect` 看具体时刻指标 |
| 看画面挑段/给用户看几张图 | `media.frames`、`media.representative-frame`、`media.contact-sheet` | `media.thumbnail` 出单张封面 |
| 规范化封装、压缩、出低清代理 | `media.transcode`、`media.proxy` | 先 `media.probe` 确认旋转/音轨 |
| 提取音频或字幕、平台 ASR 结果标准化 | `media.audio-extract`、`media.subtitle-extract`、`media.subtitle-parse` | `intervals.extract` 转区间 |
| 查找切点/转场/抖动/画质/黑帧/冻结/音频/运动问题 | 对应 `detect.*` 单检或 `detect.run` | `evidence.merge` 合并、`intervals.extract` 取区间 |
| 推导区间（如句间停顿、扣除问题区间、外扩/吸附/过滤） | `intervals.extract`、`intervals.calc` | `intervals.validate` 校验 |
| 精确/快速切出一个区间片段 | `media.extract-range`（默认流拷贝，精确用 `--mode reencode`） | `--manifest` 留证、`cut.verify` 校验 |
| 批量裁切/多段按顺序拼成新片 | `media.extract-ranges`（按区间列表机械批量裁切）；顺序拼接用 `media.concat` | 合并 `cut_manifest.json` 交 `cut.verify`；或循环 `media.extract-range` 代替批量 |
| 改画幅/横转竖/多比例分发/去黑边/旋转翻转 | `media.reframe` | 先 `media.probe` 看显示尺寸；`--fit crop/pad/blur`、`--focus`、`--background` 按画面主体决定 |
| 加速/慢放/倍速 | `media.speed` | 是否需要保留声音用 `--audio keep/drop`；`factor` 0.25–4 |
| 标题/重点文字/带底框说明 | `media.text-overlay` | 文案、出现时段 `--range`、位置、字号/颜色/底框由用户或你决定 |
| 音量不统一/响度或峰值归一 | `media.normalize-audio` | 响度用默认 `loudnorm`（目标 -16 LUFS 等可调）；峰值用 `--mode peak`；视频源默认流拷贝音频，需要纯音频/精确重编码输出 `.wav` |
| 淡入淡出/转场感 | `media.fade` | 画/音淡入淡出时长与颜色由用户或你决定；仅淡音时视频流拷贝，无音轨源仅淡音报 `NO_AUDIO` |
| 画中画/分屏叠加 | `media.pip` | 叠加素材可为视频或图片；位置、`--width-ratio`、`--margin`、`--opacity` 由你决定；只保留主视频音轨 |
| 图片做成视频/幻灯片配乐 | `media.slideshow` | items JSON 给出每张图与可选时长；画布/`--fps`/配乐 `--audio` 按需指定 |
| 视频转 GIF | `media.gif` | 整段或 `--range` 区间；`--fps`/`--width`/`--colors` 按体积与画质权衡 |
| 字幕时间轴调整/格式转换 | `media.subtitle-retime` | 整体偏移用 `--offset`、倍率用 `--scale`，非线性段落用 `--map` 锚点；输出扩展名决定格式（srt/ass/json） |
| 拼接多个视频/烧字幕/加水印/替换或混合音轨/多句配音铺轨 | `media.concat`、`media.burn-subtitles`、`media.watermark`、`media.replace-audio`、`media.audio-assemble` | 先 `media.probe` 确认尺寸/音轨/配音时长，按需 `--manifest`、`--style native`、`--range`、`--duration`；换 BGM 可 `--loop`/`--fade-in`/`--fade-out`/`--normalize`；顺序铺轨加 `--sequential`；转码可用 `--target-size-mb`/`--rotate`/`--flip`；提取原音质用 `--format original` |
| 校验区间列表或裁切产物 | `intervals.validate`、`cut.verify` | 按 `details` 修正后重跑 |

- 用户要转场特效、时间线式精修或多轨编排时，不要在本 Skill 内寻找时间线命令；用原子准备素材、证据或单步成片（拼接/烧字幕/水印/加文字/淡入淡出/画中画/改画幅/变速/换音轨/调响度）后交外部编辑器。
- 用户要“切气口/去口播废话”时，不要把气口当专属工具；按组合 D 用 `intervals.calc --op gaps` 加语义筛选，再裁切/拼接直出。

## 3. 单原子独立调用

每个原子只需显式输入即可运行；以下仅示范常用入口，全部参数以 `references/atoms.md` 与 `--help` 为准。

```bash
# 环境不确定时先自检
python scripts/run.py ops doctor

# 只探查、只取缩略图、只出代理
python scripts/run.py media probe input.mp4 --out probe.json
python scripts/run.py media thumbnail input.mp4 --out cover.jpg --at 2.0
python scripts/run.py media proxy input.mp4 --out proxy.mp4 --height 540

# 只裁一个区间（带清单留证）并校验；多段可按区间列表批量裁切
python scripts/run.py media extract-range input.mp4 --range 0.5:2.0 --out clips/c1.mp4 --mode reencode --manifest clips/c1.json
python scripts/run.py media extract-ranges input.mp4 --intervals intervals.json --out-dir clips --mode reencode --prefix seg
python scripts/run.py cut verify --manifest clips/c1.json --out clips/c1.verify.json

# 只改画幅/变速/加标题/调响度
python scripts/run.py media reframe input.mp4 --aspect 9:16 --fit crop --focus 0.5,0.4 --out vertical.mp4
python scripts/run.py media speed input.mp4 --factor 1.25 --out fast.mp4
python scripts/run.py media text-overlay input.mp4 --text "今日看点" --range 0.5:3.0 --position top-center --box --out titled.mp4
python scripts/run.py media normalize-audio input.mp4 --mode loudnorm --out normalized.mp4

# 淡入淡出 / 画中画 / 图片幻灯片 / GIF / 字幕重定时
python scripts/run.py media fade input.mp4 --video-in 0.5 --video-out 0.8 --audio-in 0.3 --audio-out 0.5 --out faded.mp4
python scripts/run.py media pip input.mp4 --overlay logo.png --position top-right --width-ratio 0.2 --out pip.mp4
python scripts/run.py media slideshow --items photos.json --duration-per-image 3.0 --audio bgm.mp3 --out slides.mp4
python scripts/run.py media gif input.mp4 --range 1.0:3.0 --fps 12 --width 480 --out demo.gif
python scripts/run.py media subtitle-retime subs.srt --offset 0.5 --out shifted.srt
python scripts/run.py media subtitle-retime subs.srt --map anchors.json --out retimed.ass

# 只做单步成片动作
python scripts/run.py media concat a.mp4 b.mp4 --out merged.mp4 --manifest merged.json
python scripts/run.py media burn-subtitles input.mp4 --subtitles subs.srt --out burned.mp4
python scripts/run.py media burn-subtitles input.mp4 --subtitles styled.ass --style native --out burned_native.mp4
python scripts/run.py media watermark input.mp4 --text "@频道名" --out watermarked.mp4 --position bottom-right --opacity 0.8 --range 0:5
python scripts/run.py media replace-audio input.mp4 --audio bgm.mp3 --mode mix --original-volume 1.0 --new-volume 0.25 --out final.mp4

# 只把多句配音按时间表铺成一条音轨（items 为 [{audio, start, tempo?}]）
python scripts/run.py media audio-assemble --items voices.json --out voice.wav --duration 12.0

# 顺序铺轨（items 只写 [{audio, tempo?}]，按数组顺序首尾相接）
python scripts/run.py media audio-assemble --items lines.json --sequential --out voice.wav

# 目标体积转码 / 旋转翻转 / 原音质提取 / 配乐循环淡变归一
python scripts/run.py media transcode input.mp4 --target-size-mb 8 --out small.mp4
python scripts/run.py media transcode input.mp4 --rotate 90 --flip h --out fixed.mp4
python scripts/run.py media audio-extract input.mp4 --format original --channels stereo --out original.wav
python scripts/run.py media replace-audio input.mp4 --audio bgm.mp3 --loop --fade-in 0.5 --fade-out 1.0 --normalize --out bgm.mp4

# 只跑一个检测器
python scripts/run.py detect quality input.mp4 --out quality.json --range 0.0:8.0

# 只做一个区间运算并校验
python scripts/run.py intervals calc --op filter --input iv.json --min-duration 0.5 --out kept.json
python scripts/run.py intervals validate kept.json --out kept.verify.json
```

- 调用前确保源文件只读；输出写到新路径；需要覆盖已有输出时才传 `--force`。
- 读取 stdout 的 JSON 信封：成功看 `out`/`out_dir`/`summary`/`warnings`，失败按 `code`/`hint` 修正。

## 4. 参考组合 A：元信息与采样

目标是快速了解素材并让 Agent 看图判断内容：

```bash
python scripts/run.py media probe input.mp4 --out probe.json
python scripts/run.py media frames input.mp4 --out-dir frames --interval 1.0 --max-frames 60
python scripts/run.py media contact-sheet --items frames_items.json --out sheets --cols 4 --rows 3
```

- 按 `frames/frames.json` 的路径生成 `frames_items.json`，或直接使用 `media.representative-frame` 选高分候选帧。
- 需要单张封面时用 `media.thumbnail`。
- 读图后由 Agent 自行判断内容与候选区间，不调用任何语义分段原子。

## 5. 参考组合 B：入库前整理

目标是规范化素材并产出可入库/可下游使用的独立产物：

```bash
python scripts/run.py media probe input.mp4 --out probe.json
python scripts/run.py media transcode input.mp4 --out normalized.mp4 --max-height 1080 --faststart
python scripts/run.py media proxy normalized.mp4 --out proxy.mp4 --height 540
python scripts/run.py media audio-extract normalized.mp4 --out audio.wav --format wav16k
python scripts/run.py media subtitle-extract input.mp4 --out subs.srt
python scripts/run.py media subtitle-parse subs.srt --out transcript.json
```

- 无音轨时 `media.audio-extract` 报 `NO_AUDIO`；无内嵌字幕时 `media.subtitle-extract` 报 `INPUT_INVALID` 并提示侧车字幕；不要伪造结果。
- 平台 ASR 的句级 JSON 可直接交给 `media.subtitle-parse` 标准化为 `transcript.json`，不聚合、不分段。
- 抽帧拼图/代表帧/缩略图按需要追加，不必全部执行。

## 6. 参考组合 C：检测与证据

目标是得到统一 `evidence.json` 供 Agent 判断或继续区间运算：

```bash
# 单遍跑全部 8 项（默认 all）
python scripts/run.py detect run input.mp4 --out evidence.json

# 只跑所需检测项，或局部范围复查
python scripts/run.py detect run input.mp4 --out evidence.json --checks cuts,transitions,audio --range 0.0:12.0

# 分开跑再合并同源证据
python scripts/run.py detect cuts input.mp4 --out cuts.json
python scripts/run.py detect quality input.mp4 --out quality.json
python scripts/run.py evidence merge cuts.json quality.json --out merged.json

# 从证据取区间列表（默认跳过 point 并 warning）
python scripts/run.py intervals extract merged.json --out intervals.json
```

- 证据是事实，不是“删不删/切不切”的决策；由 Agent 按用户意图决定下一步。
- `--checks` 与 `--skip` 只决定执行哪些检测项；未启用项不产出对应键，`producers` 只记录实际执行项。
- `detect.audio` 遇到无音轨返回 `available=false` 与 warning、退出码 0，不要当作检测失败。

## 7. 参考组合 D：口播切气口（自由组合）

“气口”是句级/语音区间之间的间隔，用通用区间运算加 Agent 语义筛选完成，不需要专属工具：

```bash
# 1) 将平台 ASR 句级 JSON（或 SRT/ASS）标准化
python scripts/run.py media subtitle-parse asr_utterances.json --out transcript.json

# 2) 提取句区间（每句 label=sentence）
python scripts/run.py intervals extract transcript.json --out sentences.json

# 3) 求相邻句之间的间隔，并按需要过滤短停顿/长间隔
python scripts/run.py intervals calc --op gaps --input sentences.json --out gaps.json
python scripts/run.py intervals calc --op filter --input gaps.json --min-duration 0.35 --max-gap 1.0 --out pauses.json

# 4) 由 Agent 按语义选出要保留的句区间并外扩/合并
python scripts/run.py intervals calc --op pad --input sentences.json --pad-before 0.08 --pad-after 0.12 --out keep_padded.json
python scripts/run.py intervals calc --op merge --input keep_padded.json --out keep_merged.json
python scripts/run.py intervals validate keep_merged.json --out keep_verify.json

# 5) 逐段精确裁切并校验；多段重组用 media.concat，烧字幕/水印/换音轨用成片原子（见组合 G）
python scripts/run.py media extract-range input.mp4 --range 0.0:3.2 --out clips/seg01.mp4 --mode reencode --manifest clips/seg01.json
python scripts/run.py cut verify --manifest clips/seg01.json --out clips/seg01.verify.json
```

- `gaps`/`filter`/`pad`/`merge`/`subtract`/`complement` 只做坐标运算；哪些话保留、哪些气口剔除由 Agent 判断，必要时先问用户标准。
- 需要按“保留句区间”一次性裁出多段时，把区间写成 `intervals.json` 交 `media.extract-ranges` 机械批量裁切（只执行给定列表、不做取舍），或循环调用 `media.extract-range`；裁完可按顺序 `media.concat` 拼成新片。
- 需要同步更新字幕时：拿句区间对应的文本重写 SRT（Agent 文本工作），交给 `media.burn-subtitles` 烧录。

## 8. 参考组合 E：多段裁切与校验

目标是按区间列表裁出多个片段并留下可复核清单：

```bash
# 1) 校验并固定区间列表
python scripts/run.py intervals validate intervals.json --out intervals.verify.json

# 2) 优先用批量入口一次裁出全部片段并写合并清单（同 extract-range 口径，纯机械执行）
python scripts/run.py media extract-ranges input.mp4 --intervals intervals.json --out-dir clips --mode reencode --prefix seg

# 2b) 也可逐段循环裁切（每段独立 --out 与 --manifest，或手工合并多条目清单）
python scripts/run.py media extract-range input.mp4 --range 0.5:2.0 --out clips/s000.mp4 --mode reencode --manifest clips/s000.json
python scripts/run.py media extract-range input.mp4 --range 3.0:4.5 --out clips/s001.mp4 --mode reencode --manifest clips/s001.json

# 3) 批量入口默认写出 clips/cut_manifest.json，可直接统一校验
python scripts/run.py cut verify --manifest clips/cut_manifest.json --out clips/verify.json

# 4) 也可逐条显式校验（--out 是待校验片段，--report 是报告）
python scripts/run.py cut verify --source input.mp4 --out clips/s000.mp4 --range 0.5:2.0 --mode reencode --report clips/s000.verify.json

# 5) 多段按顺序拼成新片
python scripts/run.py media concat clips/s000.mp4 clips/s001.mp4 --out final.mp4 --manifest final.json
```

- 默认 `stream_copy` 快且可能按关键帧外扩；需要精确帧级结果（尤其重编码/拼接前）显式用 `--mode reencode`。
- `cut verify` 失败退出码 5，完整逐条 reasons 在 `details`，不写报告；先修正再重跑。
- 多段按时间线编排、加转场/特效由外部编辑器完成；单步的字幕/水印/换音轨可用成片原子（见组合 G）。

## 9. 参考组合 F：外部编辑器协作

- **预览与精修**：用户要在 chatcut/剪映等外部编辑器里继续剪时，先用 `media.probe`、抽帧拼图、检测证据和必要裁切片段准备输入材料；预览、轨道重组、转场和导出由外部编辑器完成。
- **多视频合成新片**：对每个源视频分别 `media.probe`，按需用 `media.extract-range` 裁出单段（精确剪辑用 `--mode reencode`），再按顺序 `media.concat` 直出，或交外部编辑器按时间线合成；本 Skill 不生成草稿或时间线工程文件。
- **编辑器可回读**：由 Agent 自己读取编辑器时间线/片段坐标，换算为源媒体绝对时间后调用 `media.extract-range`、`media.inspect`、`detect.*` 或 `intervals.validate`；本 Skill 不解析任何编辑器私有格式。
- **编辑器不可回读**：只交付前序证据、区间与裁切产物；需要继续裁切时让用户给出源时间区间。

## 10. 参考组合 G：不经过编辑器直出成片

用户要求“直接出成片、不打开剪辑软件”时，按需串接单步成片原子（每步产物为下一步输入，全部只读源文件）：

```bash
# 1) 裁出要保留的区间（精确剪辑用 reencode）
python scripts/run.py media extract-range input.mp4 --range 0.5:2.0 --out work/seg1.mp4 --mode reencode --manifest work/seg1.json
python scripts/run.py media extract-range input.mp4 --range 3.0:4.5 --out work/seg2.mp4 --mode reencode --manifest work/seg2.json

# 2) 按顺序拼接（auto：参数一致流拷贝，不一致自动重编码并 warning）
python scripts/run.py media concat work/seg1.mp4 work/seg2.mp4 --out work/merged.mp4 --manifest work/merged.json

# 3) 烧录字幕（SRT/ASS；需要保留 ASS 原样式用 --style native）
python scripts/run.py media burn-subtitles work/merged.mp4 --subtitles subs.srt --out work/subtitled.mp4

# 3b) 可选：标题/重点文字叠加（文案、时段、位置由你按内容决定）
python scripts/run.py media text-overlay work/subtitled.mp4 --text "今日看点" --range 0.5:3.0 --position top-center --box --out work/titled.mp4

# 4) 叠加水印（图片或文字二选一，可只显示某时段）
python scripts/run.py media watermark work/titled.mp4 --text "@频道名" --out work/wm.mp4 --position bottom-right --opacity 0.8 --range 0:5

# 4b) 可选：横转竖/改比例（crop/pad/blur）、变速、淡入淡出、画中画、响度归一，按需串接
python scripts/run.py media reframe work/wm.mp4 --aspect 9:16 --fit blur --out work/vertical.mp4
python scripts/run.py media speed work/vertical.mp4 --factor 1.1 --out work/sped.mp4
python scripts/run.py media fade work/sped.mp4 --video-in 0.4 --video-out 0.6 --audio-in 0.2 --audio-out 0.4 --out work/faded.mp4
python scripts/run.py media pip work/faded.mp4 --overlay logo.png --position top-right --width-ratio 0.15 --out work/pip.mp4
python scripts/run.py media normalize-audio work/pip.mp4 --mode loudnorm --out work/normalized.mp4

# 4c) 可选：字幕先整体重定时/转格式再烧录；或把图片做成幻灯片视频；或把片段转成 GIF
python scripts/run.py media subtitle-retime subs.srt --offset 0.2 --out work/subs_shifted.srt
python scripts/run.py media slideshow --items photos.json --duration-per-image 3.0 --audio bgm.mp3 --out work/slides.mp4
python scripts/run.py media gif work/normalized.mp4 --range 0:3 --fps 12 --width 480 --out work/preview.gif

# 5) 替换或混合音轨
python scripts/run.py media replace-audio work/normalized.mp4 --audio bgm.mp3 --mode mix --original-volume 1.0 --new-volume 0.25 --out output/final.mp4

# 可选：逐句 TTS 配音（配音由 Agent/平台在 Skill 外生成）先按 Agent 定的时间表铺成一条音轨，再整体替换原声
# voices.json 形如 [{"audio": "tts_01.mp3", "start": 0.0}, {"audio": "tts_02.mp3", "start": 2.4, "tempo": 1.1}]
python scripts/run.py media audio-assemble --items voices.json --out work/voice.wav --duration 2.0
python scripts/run.py media replace-audio work/wm.mp4 --audio work/voice.wav --mode replace --out output/final.mp4
```

- 不需要的步骤直接跳过：只拼接就只用 `media.concat`，只烧字幕就只用 `media.burn-subtitles`。
- 拼接前可用 `media.probe` 看各输入尺寸/fps/有无音轨；`stream_copy` 遇参数不一致报 `INPUT_INVALID`（`details.mismatches`），改用默认 `auto` 或 `--mode reencode`。
- 成片原子默认参数面向大众场景（H.264/AAC mp4），需要特定位置、字号、透明度、音量时显式覆盖。
- 逐句配音铺轨：TTS 在 Skill 外生成，每句的起点、`tempo`（0.5–2.0）和总时长 `--duration` 由 Agent 按成片节奏决定；`media.audio-assemble` 只按表铺轨、补静音，重叠或超出 `--duration` 会报 `INPUT_INVALID`；如果不需要指定每句起点、只要按数组顺序首尾相接，可加 `--sequential`（items 只写 `audio/tempo`，不要写 `start`）。
- 通用处理原子只执行你给定的参数：是否横转竖/选 crop/pad/blur、`--focus` 取景焦点、`--factor` 倍速、标题文案/时段/位置、`--mode loudnorm/peak` 与目标值都由语义或用户决定；不提供自动主体跟踪、智能构图或自动选段。
- 每步检查 stdout 信封的 `summary` 与 `warnings`；最终交付 `output/final.mp4` 绝对路径、用到的步骤参数和 warnings。

## 11. 参数与不确定意图

1. **流拷贝还是重编码**：只求快速得到覆盖请求区间的片段时用默认 `stream_copy`；用户说“精确/按帧/卡点/误差小”时显式 `--mode reencode`。VFR 素材不套帧号假设，按时间口径裁切并在校验中按时间容差处理。
2. **检测范围与检测项**：长视频可先 `detect run`，再对可疑区间用单检 + `--range` 局部复查；也可以只跑用户关心的检测项（`--checks`/`--skip`）。
3. **阈值何时覆盖**：默认阈值面向通用素材；真实素材误报/漏报时先用 `--config` 单次覆盖复核并记录结果，不要擅自改全局默认。
4. **意图模糊**：用户没说清剪哪段、按什么标准筛、是否要剔除时，先询问或采用保守默认并说明取舍；画面/字幕/证据不足时保持原样，不要臆造判断。
5. **交付内容**：给绝对路径 + 关键摘要 + warnings + 未验证项；细节让用户按路径读取文件。
6. **配音落点与倍率**：`media.audio-assemble` 只执行给定时间表，不替你决定句子落点或 `tempo`；这些由你按画面节奏、字幕时间轴和实测配音时长决定，不确定时先问用户。
7. **画幅与倍速**：`media.reframe` 用 crop 会裁掉边缘、pad 会留边、blur 会补模糊背景，涉及主体取舍（`--focus`）或目标比例时先看画面再决定；`media.speed` 变声敏感时提示用户或改用无音轨/后配；`media.normalize-audio` 默认目标 -16 LUFS，平台有响度要求（如 -14）时显式传参。
8. **淡入淡出/画中画/幻灯片/GIF/字幕重定时**：淡变颜色、画中画位置/比例/透明度、幻灯片图片顺序/每张时长/配乐、GIF 区间/帧率/宽度/颜色数、字幕偏移/倍率/锚点均由用户意图或你决定后传参，原子只执行；`media.slideshow` 的 items 必须显式给出每张图路径（可带单独 `duration`），不自动配乐也不按内容挑图；`media.subtitle-retime --map` 的锚点须 `from` 与 `to` 分别严格递增，重定时后若出现负时间/重叠会报 `INPUT_RANGE`，需调整参数而非改写结果。