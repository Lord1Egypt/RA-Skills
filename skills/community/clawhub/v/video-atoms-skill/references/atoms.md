# 原子参考

本文件是运行期命令、输出契约、错误模型与配置键的完整速查，与 `python scripts/run.py --help` 及各原子参数一致。共 42 个原子：`ops` 1 + `media` 27 + `detect` 9 + `evidence` 1 + `intervals` 3 + `cut` 1。

## 目录

- [1. 通用约定与错误码](#1-通用约定与错误码)
- [2. 原子清单](#2-原子清单)
- [3. 输出契约](#3-输出契约)
- [4. 配置键与默认阈值](#4-配置键与默认阈值)

## 1. 通用约定与错误码

- **入口**：`python scripts/run.py <group> <atom> ...`；`--version` 输出版本 JSON；`--help` 查看分组或单原子参数。
- **只依赖显式路径**：原子可单用或按文件路径组合；不修改输入；输出文件/目录已存在且未传 `--force` 报 `OUTPUT_EXISTS`。
- **stdout 信封**：成功 `{ok, out, out_dir, summary, warnings[, data]}`；失败 `{ok:false, code, message, hint, details}`。成功 `out`/`out_dir` 为绝对路径或 null，`data` 用于无落盘主体的原子。
- **时间口径**：统一源媒体绝对秒（float，保留 3 位小数），区间 `[start, end)`；所有支持 `--range a:b` 的原子按局部范围执行，输出记录对应 `range`。
- **配置**：`--config <json>` 严格校验键名/类型/范围，只对当次调用生效；未列出的键报 `CONFIG_INVALID`。
- **确定性**：同输入同配置产物一致（路径字段除外），不写墙钟时间与随机值。

| 错误码 | 退出码 | 含义 / 动作 |
| --- | --- | --- |
| `INTERNAL_ERROR` | 1 | 未预期内部错误；保留 details 供排查 |
| `USAGE_INVALID` | 2 | CLI 参数缺失/冲突/非法；修正参数 |
| `CONFIG_INVALID` | 2 | `--config` 键/类型/范围非法；按配置键表修正 |
| `DEPENDENCY_MISSING` | 3 | 缺 ffmpeg/ffprobe/必需滤镜/运行依赖；按 hint 安装并运行 `ops doctor` |
| `ENCODER_MISSING` | 3 | 缺必需编码器（如 libx264）；按 hint 安装 |
| `INPUT_NOT_FOUND` | 4 | 输入文件不存在；检查路径 |
| `INPUT_INVALID` | 4 | 输入结构/契约/模式/JSON 非法；按 message 修正 |
| `INPUT_RANGE` | 4 | 区间非法或越界（`0 <= start < end` 且不超过源时长） |
| `PROBE_FAILED` | 4 | ffprobe 无法解析媒体；检查文件完整性/格式 |
| `NO_AUDIO` | 4 | 源无音轨，无法提取音频；改用无音频流程 |
| `OUTPUT_EXISTS` | 4 | 输出已存在；换路径或确认后显式 `--force` |
| `DETECT_FAILED` | 5 | 检测执行失败；看 hint/details 与输入格式 |
| `INTERVALS_INVALID` | 5 | 区间列表校验失败；按 `details.errors` 逐条修正 |
| `CUT_FAILED` | 5 | 裁切失败（容器/编码/输出异常）；看 hint/details |
| `MEDIA_FAILED` | 5 | 媒体处理原子（拼接/烧字幕/水印/换音轨等）FFmpeg 执行失败；看 hint/details |
| `VERIFY_FAILED` | 5 | 校验未通过；按 `details.entries[].reasons` 修正 |

## 2. 原子清单

### ops

| 原子 | 命令 | 说明 |
| --- | --- | --- |
| `ops.doctor` | `python scripts/run.py ops doctor` | 自检 Python/ffmpeg/ffprobe/必需滤镜/编码器/运行依赖/CJK 字体（可选）；必需依赖缺失返回 `DEPENDENCY_MISSING`（退出码 3）与安装 hint |

### media

| 原子 | 命令 | 说明 |
| --- | --- | --- |
| `media.probe` | `python scripts/run.py media probe <source> [--out probe.json]` | 探测结构元信息（视频/音频/图片、VFR、旋转与显示尺寸、字幕流与侧车）；不做响度/静音测量 |
| `media.inspect` | `python scripts/run.py media inspect <video> --at t1,t2 \| --range a:b [--out inspect.json]` | 按时刻或区间采样画面指标与音频摘要（luma/锐度/曝光/帧差/运动类型/峰值/静音） |
| `media.frames` | `python scripts/run.py media frames <video> --out-dir <dir> [--times t1,t2 \| --range a:b --interval s] [--max-frames 60] [--width 1280] [--format jpg\|png] [--force]` | 抽帧并输出 `f_XXX.jpg/png` + `frames.json`；超出上限均匀抽样并告警 |
| `media.thumbnail` | `python scripts/run.py media thumbnail <source> --out <file> [--at 0] [--width 640] [--max-edge 512] [--from-frame <image>] [--force]` | 视频取帧缩略图；图片/`--from-frame` 按长边缩放并保留 alpha |
| `media.representative-frame` | `python scripts/run.py media representative-frame <video> --out-dir <dir> [--top 1] [--min-gap 1.0] [--range a:b] [--width 1280] [--force]` | 每 0.5s 候选按锐度/曝光/稳定性确定性打分，输出 `rep_XX.jpg` + `representative.json` |
| `media.contact-sheet` | `python scripts/run.py media contact-sheet --items <items.json> --out <dir> [--cols 4] [--rows 3] [--cell-width 320] [--force]` | 按 `[{image,label,caption,group?}]` 分页拼图，输出 `contact_XX.jpg` + `index.json`；缺 CJK 字体告警不崩 |
| `media.transcode` | `python scripts/run.py media transcode <source> --out <file> [--max-height 1080] [--fps keep\|<num>] [--crf 23] [--preset medium] [--audio aac\|copy] [--target-size-mb <MB>] [--rotate 90\|180\|270] [--flip h\|v\|hv] [--faststart] [--force]` | 规范化转码：H.264+AAC mp4、按显示尺寸只缩小并取偶、旋转归正；`--rotate 90/180/270` 顺时针（90/270 先交换显示宽高再缩放）、`--flip h/v/hv`（先旋转后翻转）；`--target-size-mb` 按 `1 MB=1024×1024 字节` 估算总码率、扣除音频（`aac`=128k，`copy`=源音轨 bit_rate 或 128k 兜底）后 libx264 两遍码率编码（优先于 `--crf`，视频码率 <50 kbps 报 `USAGE_INVALID`）；无音轨 warning；`summary` 含 `rotate/flip/target_size_mb/video_bitrate_kbps`（target 模式 `crf=null`） |
| `media.proxy` | `python scripts/run.py media proxy <source> --out <file> [--height 540] [--crf 28] [--force]` | 低码率代理视频（关键帧间隔 6、faststart） |
| `media.extract-range` | `python scripts/run.py media extract-range <source> --range a:b --out <file> [--mode stream_copy\|reencode] [--manifest cut_manifest.json] [--config cfg.json] [--force]` | 单区间裁切：默认 `stream_copy` 按关键帧外扩覆盖请求区间；`reencode` 按帧精确（容差 `cut.max_frame_drift`）；VFR 走时间口径 |
| `media.extract-ranges` | `python scripts/run.py media extract-ranges <source> --intervals <intervals.json> --out-dir <dir> [--prefix seg] [--mode stream_copy\|reencode] [--manifest cut_manifest.json] [--config cfg.json] [--force]` | 按 `intervals.json` 区间列表批量裁切（同 `extract-range` 口径，纯机械执行）：输出 `<prefix>_000.mp4…` 与合并 `cut_manifest.json`（默认 `<out-dir>/cut_manifest.json`）；空/坏区间列表 `INPUT_INVALID`（`details.errors`）、越界 `INPUT_RANGE`；任一条失败中止并清理本次已产出片段（不删除运行前已存在文件）；`warnings` 带 `seg_000:` 前缀 |
| `media.reframe` | `python scripts/run.py media reframe <video> --out <file> [--aspect W:H \| --size WxH] [--fit crop\|pad\|blur] [--focus x,y] [--background black\|#RRGGBB] [--rotate 90\|180\|270] [--flip h\|v\|hv] [--auto-crop] [--force]` | 画幅重构：至少给 aspect/size/rotate/flip/auto-crop 之一；`aspect` 取源长边为输出长边推另一边取偶；`size` 须偶数；`fit=crop` 按 `focus` 裁剪、`pad` 居中补背景色、`blur` 模糊背景居中放前景；`--auto-crop` 用 `cropdetect=24:2:0` 去黑边（无黑边 warning）；输出 H.264 crf20 + AAC 192k |
| `media.speed` | `python scripts/run.py media speed <video> --factor <0.25-4> --out <file> [--audio keep\|drop] [--force]` | 变速：`setpts` + `atempo` 链（每级 0.5–2.0）；`--audio keep` 同步变速音轨、无音轨 warning；`drop` 输出无音轨；输出 H.264 crf20 + AAC 192k |
| `media.text-overlay` | `python scripts/run.py media text-overlay <video> (--text "文字" \| --text-file <txt>) --out <file> [--range a:b] [--position top-left\|top-center\|...\|bottom-right] [--margin 24] [--font 族名或路径] [--font-size N] [--font-color white\|#RRGGBB] [--outline 2] [--outline-color black\|#RRGGBB] [--opacity 1.0] [--box] [--box-color black] [--box-opacity 0.5] [--box-padding 12] [--line-spacing 8] [--force]` | 叠加标题/重点文字：9 宫格位置（默认 center），`--range` 限定时段；默认字号 `max(12, round(h*0.06))`；`--box` 加底框；颜色非法/空文本/参数越界 `USAGE_INVALID`，缺文本文件 `INPUT_NOT_FOUND`，缺字体 `DEPENDENCY_MISSING`；输出 H.264 crf20 + AAC 192k |
| `media.normalize-audio` | `python scripts/run.py media normalize-audio <video\|audio> --out <file> [--mode loudnorm\|peak] [--target-lufs -16] [--true-peak -1.5] [--lra 11] [--target-peak-db -1.0] [--force]` | 响度/峰值归一：`loudnorm` 用 `loudnorm=I:TP:LRA,aresample=48000`；`peak` 先 `volumedetect` 测 `max_volume` 再 `volume=<gain>dB`（静音 warning 不改电平）；视频源且 `--out` 非 `.wav` 时视频流拷贝 + AAC 192k，否则输出 PCM 16-bit 48kHz 立体声 WAV；音频源须 `.wav` 输出；无音轨 `NO_AUDIO` |
| `media.fade` | `python scripts/run.py media fade <video> --out <file> [--video-in 0] [--video-out 0] [--color black\|#RRGGBB] [--audio-in 0] [--audio-out 0] [--force]` | 画/音淡入淡出：至少给一项 >0 的时长（负值或全 0 报 `USAGE_INVALID`）；视频用 `fade`（`--color` 默认 black，淡出起点=时长-`video-out`）、音频用 `afade`；仅音频淡变时视频流拷贝；视频或音频淡变时长超过源时长报 `INPUT_RANGE`；无音轨源仅淡音报 `NO_AUDIO`，同时淡视频则 warning 并忽略音频淡变；输出 H.264 crf20 + AAC 192k |
| `media.pip` | `python scripts/run.py media pip <main_video> --overlay <video\|image> --out <file> [--position top-left\|top-right\|bottom-left\|bottom-right\|center] [--width-ratio 0.3] [--margin 16] [--opacity 1.0] [--force]` | 画中画/分屏叠加：叠加素材等比缩放到主视频宽度 `--width-ratio`（(0,1]，不超出主画面）并取偶；5 个位置（默认 top-left）、`--margin` ≥0、`--opacity` 0–1；图片循环铺满主视频，视频播完后显示主画面（`eof_action=pass`）；保留主视频音轨（无音轨则 `-an`）；叠加素材音轨忽略并 warning；输出 H.264 crf20 + AAC 192k |
| `media.slideshow` | `python scripts/run.py media slideshow --items <items.json> --out <file> [--duration-per-image 3.0] [--fps 30] [--size WxH] [--audio <audio\|video>] [--force]` | 多图合成 mp4：items 为非空数组 `[{image, duration?}]`（`image` 相对路径按 items 目录解析；未知键/缺字段/空数组 `INPUT_INVALID`；缺图 `INPUT_NOT_FOUND`）；每张图等比缩放并居中补黑边到画布（默认首图尺寸取偶，或 `--size` 偶数），`--fps` 1–120；可选 `--audio` 配乐（无音轨 `NO_AUDIO`，短补静音/长截断）；输出 H.264 crf20 + AAC 192k |
| `media.gif` | `python scripts/run.py media gif <video> --out <file.gif> [--range a:b] [--fps 12] [--width 480] [--colors 256] [--force]` | 视频整段或区间转循环 GIF（`palettegen`+`paletteuse`）：`--out` 须 `.gif`；`--fps` 1–50、`--width` ≥2、`--colors` 2–256；`--range` 越界 `INPUT_RANGE`；输出无音轨；`summary` 含 `range/fps/width/colors/probe` |
| `media.subtitle-retime` | `python scripts/run.py media subtitle-retime <file.srt\|.ass\|.json> --out <file.srt\|.ass\|.json> [--offset <sec>] [--scale <factor>] [--map <points.json>] [--force]` | 字幕重定时与格式转换：`--offset`/`--scale` 线性重定时 `new=old×scale+offset`，或 `--map` 锚点 JSON `{"points": [[from,to],...]}`（≥2 对、from/to 分别严格递增）分段线性映射；`--map` 与 offset/scale 互斥，至少给一项；重定时后负数/`end<=start`/重叠报 `INPUT_RANGE`；输出 `.json` 为 transcript、`.srt`、`.ass`（内置统一样式 1280×720 白字底部）；`summary` 含 `output_format/offset/scale/map/input_range/output_range/sentence_count` |
| `media.audio-extract` | `python scripts/run.py media audio-extract <source> --out <wav> [--format wav16k\|wav48k\|original] [--channels mono\|stereo] [--range a:b] [--force]` | 提取 PCM 16-bit WAV：默认 `wav16k`（单声道 16kHz）、`wav48k`（单声道 48kHz）、`original`（保留源采样率与默认源声道）；`--channels mono\|stereo` 覆盖声道；无音轨 `NO_AUDIO`（退出码 4）；不提供 `copy` |
| `media.subtitle-extract` | `python scripts/run.py media subtitle-extract <source> --out <file.srt\|.ass> [--stream <index>] [--language <tag>] [--force]` | 提取内嵌字幕流；无字幕流 `INPUT_INVALID` 并提示同名侧车字幕 |
| `media.subtitle-parse` | `python scripts/run.py media subtitle-parse <file.srt\|.ass\|.json> [--out transcript.json]` | 解析 SRT/ASS/ASR JSON 为 `transcript.json`；校验非空/顺序/重叠/`end<=start`，不聚合不分段 |
| `media.concat` | `python scripts/run.py media concat <video1> <video2> [video3...] --out <file> [--mode auto\|stream_copy\|reencode] [--manifest concat_manifest.json] [--force]` | 按顺序拼接多个视频：`auto` 在参数一致时流拷贝、不一致时自动重编码并 warning；`reencode` 归一化到首输入显示尺寸与 fps（无音轨补静音）；`stream_copy` 参数不一致报 `INPUT_INVALID`；仅支持文件路径输入；输出 H.264 crf23 medium + AAC 192k |
| `media.burn-subtitles` | `python scripts/run.py media burn-subtitles <video> --subtitles <file.srt\|.ass> --out <file> [--style unified\|native] [--position bottom\|top] [--font-size N] [--font-color white\|#RRGGBB] [--outline 2.0] [--font 字体族名] [--force]` | 把 SRT/ASS 字幕烧录进画面（libass 渲染）：`--style unified`（默认）统一重写 ASS 样式，默认字号 `max(12, round(h*0.045))`、描边 2.0；`--style native` 仅限 `.ass`，保留原 ASS 样式（不可再传自定义样式参数，summary 样式字段为 null）；空/坏字幕 `INPUT_INVALID`，缺字体告警不崩；输出 libx264 crf20 + AAC 192k |
| `media.watermark` | `python scripts/run.py media watermark <video> (--image <png> \| --text "文字") --out <file> [--position top-left\|top-right\|bottom-left\|bottom-right\|center] [--margin 16] [--opacity 1.0] [--width-ratio 0.12] [--font-size N] [--font-color white\|#RRGGBB] [--range a:b] [--force]` | 图片或文字水印（二选一互斥必选）；图片默认宽度占画面 12%，文字默认字号 `max(12, round(h*0.04))`；`--range` 仅在该时段显示（越界 `INPUT_RANGE`，summary `range` 记录或 null）；输出 libx264 crf20 + AAC 192k |
| `media.replace-audio` | `python scripts/run.py media replace-audio <video> --audio <audio\|video> --out <file> [--mode replace\|mix] [--original-volume 1.0] [--new-volume 1.0] [--fade-in 0] [--fade-out 0] [--loop] [--normalize] [--force]` | 替换或混合音轨：`replace` 用新音频替换原音轨（视频流拷贝，音频按源时长裁齐/补静音）；`mix` 原声与新音频混合（源无音轨退化为 `replace` 并 warning）；`--fade-in/--fade-out` 仅作用于新音频（in+out 超视频时长 `INPUT_RANGE`）；`--loop` 循环新音频铺满视频；`--normalize` 先对新音频 `loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000`；音频无音轨 `NO_AUDIO`；输出视频流拷贝 + AAC 192k；`summary` 含 `fade_in/fade_out/loop/normalize` |
| `media.audio-assemble` | `python scripts/run.py media audio-assemble --items <items.json> --out <voice.wav> [--duration <sec>] [--sequential] [--force]` | 按给定时间表把多句配音/音频铺成一条音轨（纯机械执行，不做 TTS 与语义对位）：默认 items 为非空数组 `[{audio, start, tempo?}]`（`audio` 相对路径按 items 目录解析；`start` 秒 ≥0；`tempo` 可选 0.5–2.0，`atempo`），按 `start` 排序，重叠或超出 `--duration` 报 `INPUT_INVALID`；`--sequential` 时 items 仅允许 `audio/tempo`（禁止 `start`，出现报 `INPUT_INVALID`），按数组顺序从 0 首尾相接；间隙/尾部补静音；输出 PCM 16-bit 48kHz 立体声 WAV（`--out` 须 `.wav`）；无音轨 `NO_AUDIO`、缺文件 `INPUT_NOT_FOUND`、解码失败 `MEDIA_FAILED`；`summary` 含 `sequential` |

### detect

所有单检与 `detect run` 共用 `--out evidence.json [--range start:end] [--config cfg.json] [--force]`；`--out` 必填。输出统一 `evidence` 契约，局部 `--range` 时 `range` 为局部区间、条目时间为源绝对秒。

| 原子 | 命令 | 说明 |
| --- | --- | --- |
| `detect.cuts` | `python scripts/run.py detect cuts <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 硬切检测，输出 point/`hard_cut`，`data={diff,hist,fingerprint}` |
| `detect.transitions` | `python scripts/run.py detect transitions <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 转场检测：interval/`fade_in`/`fade_out`/`fade_to_black`/`fade_to_white`/`dissolve`/`other` |
| `detect.stability` | `python scripts/run.py detect stability <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 稳定性检测，interval/`unstable`，`data.kind` 为 `vertical_jitter`/`fast_pan`/`fast_zoom`/`jitter`/`handheld`，`severity=low\|medium\|high` |
| `detect.quality` | `python scripts/run.py detect quality <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 画质与白帧：interval/`low_sharpness`/`low_contrast`/`overexposed`/`underexposed`/`bad_exposure`/`white`；输出 `series.quality_samples` |
| `detect.black` | `python scripts/run.py detect black <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 黑帧检测，interval/`black` |
| `detect.freeze` | `python scripts/run.py detect freeze <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 冻结帧检测，interval/`freeze`（排除黑帧内部） |
| `detect.audio` | `python scripts/run.py detect audio <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 静音/削波区间（`silence`/`clipping`）+ `stats.audio{available,loudness_lufs,mean_volume_db,max_volume_db,non_silent_ratio}`；无音轨 `available=false`、warning、退出码 0 |
| `detect.motion` | `python scripts/run.py detect motion <source> --out evidence.json [--range a:b] [--config cfg.json] [--force]` | 光流运动序列：`series.motion_samples[]` + `stats.motion_profile{segments,events}`，`items=[]` |
| `detect.run` | `python scripts/run.py detect run <source> --out evidence.json [--checks all\|none\|cuts,transitions,...] [--skip cuts,...] [--range a:b] [--config cfg.json] [--force]` | 单遍解码执行已启用检测项（默认 8 项全开）；`producers` 固定顺序仅记录实际执行项，未启用项不产出对应 `items/series/stats` 键；`stability` 与 `motion` 独立，同时启用共享光流 |

### evidence

| 原子 | 命令 | 说明 |
| --- | --- | --- |
| `evidence.merge` | `python scripts/run.py evidence merge <evidence1.json> <evidence2.json> [...] --out evidence.json [--force]` | 合并同源同 range 的多个 evidence；重复 producer、source/range/基础 stats 冲突或 `config_override` 冲突报 `INPUT_INVALID`，失败不写半成品 |

### intervals

通用约束：`--out` 已存在且未传 `--force` 报 `OUTPUT_EXISTS`（退出码 4）；输入不修改；时间保持源绝对秒；输出条目 `data={}`。

| 原子 | 命令 | 说明 |
| --- | --- | --- |
| `intervals.extract` | `python scripts/run.py intervals extract <evidence\|transcript\|intervals.json> --out intervals.json [--label a,b] [--min-score s] [--min-duration s] [--max-duration s] [--force]` | 提取区间列表并排序：evidence 取 `type="interval"` 条目（默认跳过 point 并 warning）；transcript 每句转 `label="sentence"`；intervals 复制并过滤；保留 `source/range` 与区间 `data` |
| `intervals.calc` | `python scripts/run.py intervals calc --op union\|intersect\|subtract\|complement\|gaps\|merge\|filter\|pad\|snap --input <intervals.json> [--with <intervals\|evidence.json>] [--range a:b] [--label name] [--min-duration s] [--max-duration s] [--min-score s] [--max-gap s] [--pad-before s] [--pad-after s] [--tolerance s] --out intervals.json [--force]` | 通用区间代数：`union/intersect/subtract/complement/gaps` 生成新边界；`merge/filter/pad/snap` 保留原标签与 score；`intersect/subtract/snap` 必须带 `--with`，`complement` 需 `--range` 或输入 `range`；`snap` 默认容差 0.3s，`--with` 为 evidence 时取 point 事件；输出升序、无重叠并裁剪到输出 `range` |
| `intervals.validate` | `python scripts/run.py intervals validate <intervals.json> [--range a:b] [--out verify.json] [--force]` | 校验结构（`kind=intervals`、`version=1`、`start < end`、升序、在 `--range`/自带 range 内、字段类型）；合法返回 `{ok,errors,warnings,source}`（`--out` 写 kind=verify）；失败退出码 5 `INTERVALS_INVALID`，`details` 为完整结果且不写 `--out` |

### cut

| 原子 | 命令 | 说明 |
| --- | --- | --- |
| `cut.verify` | `python scripts/run.py cut verify --manifest <cut_manifest.json> [--mode stream_copy\|reencode] [--max-frame-drift 1] [--out verify.json] [--report verify.json] [--config cfg.json] [--force]`；显式单条：`python scripts/run.py cut verify --source <video> --out <clip> --range a:b --mode stream_copy\|reencode [--max-frame-drift 1] [--report verify.json] [--config cfg.json]` | 校验裁切产物与 `cut_manifest.json`，不做裁切动作：检查文件存在/非空/可探测、输出时长、清单 `actual_range` 一致性（0.001s，缺失则实测填充；CFR `reencode` 以输出视频流时长核对/换算，音频填充导致容器时长更长时不误判）；`reencode` 比较起止帧/时间漂移；`stream_copy` 校验关键帧覆盖（`actual_start<=requested_start+0.001`、`actual_end>=requested_end-0.001` 且与 `keyframe_before` 一致）；清单模式 `--out`/`--report` 均为报告路径，显式模式 `--out` 是被校验裁切文件、`--report` 是报告路径；失败退出码 5 `VERIFY_FAILED`，`details` 为完整 verify 对象且不写报告 |

## 3. 输出契约

所有 JSON 产物带 `kind` 与 `version=1`（有源文件时带绝对路径 `source`）。核心产物：

| kind | 产生原子 | 关键字段 |
| --- | --- | --- |
| `probe` | `media.probe` | `source`, `media_type`, `duration`, `fps`, `vfr`, `width/height`, `display_width/display_height`, `rotation`, `has_audio`, `subtitle_streams`, `sidecar_subtitles`, `warnings` |
| `inspect` | `media.inspect` | `source`, `range`, `points[]`（luma/锐度/曝光/帧差/运动类型/音频摘要，未测为 null） |
| `frames` | `media.frames` | `source`, `range`, `fps`, `frames[]`（`time`, `path`）, `warnings` |
| `representative` | `media.representative-frame` | `source`, `range`, `items[]`（`path`, `time`, `score`, `metrics`） |
| `contact_sheet` | `media.contact-sheet` | `pages[]`（`index`, `path`, `items[]`）, `warnings` |
| `transcript` | `media.subtitle-parse` | `source`, `duration`, `sentences[]`（`index`, `start`, `end`, `text`） |
| `evidence` | `detect.*` / `evidence.merge` | `source`, `range`, `producers[]`, `items[]`（`type=point\|interval`, `label`, `start`, `end`, `score`, `data`）, `series`, `stats`, `warnings` |
| `intervals` | `intervals.*` | `source`, `range`, `intervals[]`（`start`, `end`, `label`, `score`, `data`）, `warnings` |
| `cut_manifest` | `media.extract-range --manifest` / `media.extract-ranges` | `entries[]`（`source`, `output`, `requested_range`, `actual_range`, `requested_start_frame/end_frame`, `actual_start_frame/end_frame`, `mode`, `keyframe_before`, `drift_frames`, `warnings`）；`extract-ranges` 默认写 `<out-dir>/cut_manifest.json`，顺序同输出编号 |
| `concat_manifest` | `media.concat --manifest` | `output`, `requested_mode`, `mode`（实际生效模式）, `inputs[]`, `total_duration`, `output_duration`, `drift`, `warnings`（`auto` 回退 reencode 时 `mode=reencode`、`requested_mode=auto` 且 warnings 记录不一致项） |
| `verify` | `intervals.validate` / `cut.verify` | `ok`, `entries[]` 或 `errors[]`, `warnings` |

详细字段语义：

- `evidence.items[].type` 为 `point`（如硬切点 `start==end`）或 `interval`；`producers` 固定顺序 `cuts,transitions,stability,quality,black,freeze,audio,motion`，只记录实际执行项。
- `evidence.items[].label` 枚举：`hard_cut`；`dissolve/fade_in/fade_out/fade_to_black/fade_to_white/other`；`unstable`；`low_sharpness/low_contrast/overexposed/underexposed/bad_exposure/white`；`black`；`freeze`；`silence/clipping`。
- `cut_manifest` 中 `mode` ∈ `stream_copy/reencode`；`drift_frames = actual_start_frame - requested_start_frame`；VFR 素材帧号字段可为 `null`。
- `cut.verify` 的 verify 对象：`{kind:"verify",version:1,ok,entries:[{source,output,pass,reasons,requested_range,actual_range,mode,drift_frames}],warnings}`；失败时 `details` 即该对象。
- 成片/通用处理原子不新增 JSON `kind`，均返回 `out`/`out_dir` + `summary`（含 `probe`）+ `warnings`：`extract-ranges` 含 `interval_count/mode/prefix/outputs/durations/manifest`；`reframe` 含 `source_size/target_size/fit/focus/background/rotate/flip/auto_crop/probe`；`speed` 含 `factor/audio/source_duration/expected_duration/probe`；`text-overlay` 含 `text/text_file/text_source/range/position/margin/font/font_size/font_color/outline/outline_color/opacity/box/box_color/box_opacity/box_padding/line_spacing/probe`；`normalize-audio` 含 `mode/output_format/target_lufs/true_peak/lra/target_peak_db/measured_peak_db/applied_gain_db/probe`；`fade` 含 `video_in/video_out/color/audio_in/audio_out/probe`；`pip` 含 `overlay/overlay_type/overlay_size/position/margin/opacity/width_ratio/probe`；`slideshow` 含 `item_count/total_duration/fps/size/audio/images/probe`；`gif` 含 `range/fps/width/colors/probe`；`subtitle-retime` 含 `output_format/offset/scale/map/input_range/output_range/sentence_count`；`burn-subtitles` 含 `style`（`native` 时样式字段为 null）；`watermark` 含 `range`。

## 4. 配置键与默认阈值

`--config` JSON 仅接受下列键（点号表示嵌套对象；未列出报 `CONFIG_INVALID`）：

- `detect.hard_cut.{diff,hist,merge_gap_seconds}`
- `detect.transitions.{fade_luma_low,fade_luma_high,white_quantile_diff,fade_edge_seconds,fade_mid_seconds,dissolve_diff_min,dissolve_diff_max,dissolve_hist_min,dissolve_hist_max,dissolve_min_seconds}`
- `detect.stability.{window_seconds,hop_seconds,jitter_residual_min,jitter_accel_ratio,fast_pan_px_s,fast_zoom_pct_s,sustain_seconds,vjerk_zero_cross_min,vjerk_amp_h_ratio,handheld_residual_median,handheld_entropy_min,merge_gap_seconds}`
- `detect.quality.{bucket_seconds,low_sharpness_var,low_sharpness_std_min,low_brightness,high_brightness,low_contrast_std,bad_exposure_pixel_ratio,white_luma,white_quantile_diff,white_min_seconds}`
- `detect.black.{min_seconds,pic_th,pix_th}`；`detect.freeze.{noise,min_seconds}`
- `detect.audio.{silence_noise_db,silence_min_seconds,clip_dbfs}`
- `detect.motion.{motion_fps,flow_width}`
- `cut.max_frame_drift`

常用默认值：

| 项 | 默认值 |
| --- | --- |
| 硬切 | `diff=0.35`、`hist=0.18`、合并间隔 `0.25s` |
| 转场 | dissolve diff 带 `0.18–0.34` 且持续 ≥0.5s；黑/白过渡 `mean_luma ≤10 / ≥245`，白场分位差 ≤12，持续 0.2–0.3s |
| 稳定性 / 运动 | 滑窗 `1.0s`/步进 `0.5s`；`fast_pan ≥120 px/s`、`fast_zoom ≥40 %/s`；`motion_fps=8`、`flow_width=320`（最长边上限，等比缩放） |
| 画质 / 白帧 | 清晰度 0.5s 桶拉普拉斯方差中位数 `<45` 且亮度标准差 `≥25`；欠曝 `<24`、过曝 `>232`、低对比 `std<25`、异常像素占比 `≥45%`；白帧持续 `≥0.4s` |
| 黑帧 / 冻结 | `blackdetect d=0.4 pic_th=0.98 pix_th=0.10`；`freezedetect n=0.003 d=0.6` |
| 音频 | `silencedetect noise=-40dB d=0.25`；削波阈值 `-0.1 dBFS` |
| 采样 / 拼图 | 抽帧 `max_frames=60`、`width=1280`；代表帧 `top=1`、`min_gap=1.0s`；拼图 `4×3`、`cell_width=320` |
| 转码 / 代理 | 转码 `max_height=1080`、`fps=keep`、`crf=23`、`preset=medium`、`audio=aac`（128k）；可选 `target_size_mb`（1 MB=1024×1024 字节，两遍码率，视频码率 <50 kbps 报 `USAGE_INVALID`）、`rotate` 90/180/270、`flip` h/v/hv；音频提取 `format=wav16k`（默认，单声道 16kHz）/`wav48k`/`original`（源采样率+默认源声道），`--channels mono\|stereo`；代理 `height=540`、`gop=6`、`crf=28` |
| 裁切 / 区间 | `mode=stream_copy`、`max_frame_drift=1`；`snap tolerance=0.3s`；`merge max-gap=0`；`pad=0` |
| 成片原子 | `concat mode=auto`（reencode：crf23/medium + AAC 192k/48k/stereo，fps=首输入或 30）；`burn-subtitles style=unified`、`position=bottom`、`outline=2.0`、`font-color=white`；`watermark position=bottom-right`、`margin=16`、`opacity=1.0`、`width-ratio=0.12`、`range=null`；`replace-audio mode=replace`、`original-volume=1.0`、`new-volume=1.0`、`fade-in=0`、`fade-out=0`、`loop=off`、`normalize=off` |
| 配音铺轨 | `audio-assemble`：输出 PCM 16-bit 48kHz 立体声 WAV；`tempo` 默认 1.0（范围 0.5–2.0）；`--sequential` 禁 `start`、按数组顺序首尾相接；`--duration` 缺省为最后一项结束；间隙与尾部补静音 |
| 批量裁切 | `extract-ranges`：`prefix=seg`、`mode=stream_copy`；清单默认 `<out-dir>/cut_manifest.json` |
| 画幅重构 | `reframe`：`fit=crop`、`focus=0.5,0.5`、`background=black`；`cropdetect=24:2:0`；`boxblur=20:2`；输出 crf20 + AAC 192k |
| 变速 | `speed`：`factor` 范围 0.25–4、`audio=keep`；atempo 每级 0.5–2.0；输出 crf20 + AAC 192k |
| 文字叠加 | `text-overlay`：`position=center`、`margin=24`、`font-size=max(12, round(h*0.06))`、`font-color=white`、`outline=2`、`outline-color=black`、`opacity=1.0`、`box=off`（`box-color=black`、`box-opacity=0.5`、`box-padding=12`）、`line-spacing=8` |
| 响度归一 | `normalize-audio`：`mode=loudnorm`、`target-lufs=-16`（[-70,-5]）、`true-peak=-1.5`（[-9,0]）、`lra=11`（[1,50]）；`peak` 模式 `target-peak-db=-1.0`（[-30,0]）；视频流拷贝 + AAC 192k 或 PCM 16-bit 48kHz 立体声 WAV |
| 淡入淡出 | `fade`：`video-in/video-out/audio-in/audio-out=0`、`color=black`；输出 crf20 + AAC 192k（仅音频淡变时视频流拷贝） |
| 画中画 | `pip`：`position=top-left`、`width-ratio=0.3`、`margin=16`、`opacity=1.0`；输出 crf20 + 主视频 AAC 192k（或无音轨） |
| 图片幻灯片 | `slideshow`：`duration-per-image=3.0`、`fps=30`；画布默认首图尺寸取偶最小 2；输出 crf20 + 可选 AAC 192k |
| 视频转 GIF | `gif`：`fps=12`、`width=480`、`colors=256`；`palettegen` + `paletteuse`（bayer dither，`bayer_scale=5`） |
| 字幕重定时 | `subtitle-retime`：线性 `offset=0.0`、`scale=1.0`；映射模式按锚点分段线性插值；输出 `.json`/`.srt`/`.ass`（内置统一样式 1280×720 白字底部） |

## 5. 成片原子处理约定

- 拼接（`media.concat`）：仅接受多个视频文件路径（`>=2`），不支持图片；`auto` 只有在各输入编码/分辨率/显示尺寸/fps/像素格式/音轨存在性/音频参数一致时才流拷贝，否则自动重编码并给出 warning；`stream_copy` 遇不一致直接报 `INPUT_INVALID`（`details.mismatches` 列出差异）；输出时长与输入总时长偏差超 `max(0.3s, 2%)` 告警。
- 烧字幕（`media.burn-subtitles`）：字幕先按 `subtitle_parse` 同口径解析（校验非空/顺序/重叠），再统一生成 ASS 烧录；支持 SRT 与 ASS；`--font-color` 接受颜色名或 `#RRGGBB`；`--font` 缺省自动探测可用 CJK 字体族名，无字体时 warning 并回退 libass 默认。
- 水印（`media.watermark`）：`--image` 与 `--text` 互斥必选；图片水印按 `width-ratio` 缩放后叠加并应用 `opacity`；文字水印用 `drawtext`（字体文件复制到临时目录避免路径转义问题）。
- 换音轨（`media.replace-audio`）：`replace` 视频流直接拷贝、音频重编码 AAC 192k 并按源视频时长裁齐/补静音；`mix` 使用 `amix normalize=0` 按 `original-volume`/`new-volume` 混合；音量与淡变时长必须是非负有限数；`--fade-in/--fade-out` 仅作用新音频（in+out 超视频时长 `INPUT_RANGE`）；`--loop` 用 `-stream_loop -1` 循环新音频（先 atrim 到视频时长再归一/音量/淡变）；`--normalize` 用 `loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000`。
- 配音铺轨（`media.audio-assemble`）：`--items` 为 JSON 数组 `[{audio, start, tempo?}]`，`audio` 相对路径按 items 文件所在目录解析；每项用 FFmpeg 解码为 48kHz 立体声 s16le（`tempo != 1.0` 时 `atempo`）；按采样帧计算落位，默认按 `start` 升序检查重叠（报 `INPUT_INVALID`，`details` 给出重叠项与前项）；`--sequential` 时 items 仅允许 `audio/tempo`（禁止 `start`），按数组原序从 0 首尾相接；`--duration` 指定总时长，任一超出报 `INPUT_INVALID`；间隙与尾部写静音；只接受 `.wav` 输出，`summary` 含 `item_count/sample_rate/channels/total_duration/last_end/requested_duration/sequential/placements/probe`。
- 烧字幕样式（`media.burn-subtitles --style`）：`unified`（默认）重写为统一 ASS；`native` 仅允许 `.ass`（SRT 报 `USAGE_INVALID`），校验解析通过后把原 ASS 原样交 libass 渲染，保留字体/颜色/定位/特效；`native` 下传与默认不同的 `--font/--font-size/--font-color/--outline/--position` 报 `USAGE_INVALID`。
- 限时水印（`media.watermark --range a:b`）：overlay 与 drawtext 都加 `enable='between(t,start,end)'`，只在该时段显示；超出源时长报 `INPUT_RANGE`；`summary.range` 为 `[start,end]`（未给为 `null`）。
- 批量裁切（`media.extract-ranges`）：按 `intervals.validate` 同口径校验 `--intervals`（空列表/坏结构/越界文件 range 报 `INPUT_INVALID` 且 `details.errors` 列出问题）；输出前缀须非空且不含路径分隔符；开始前检查全部目标与清单存在性；逐条按 `extract-range` 执行，任一条失败清理本次新产出并抛出原错误；合并清单可直接交 `cut.verify --manifest` 校验。
- 画幅重构（`media.reframe`）：`aspect`/`size` 互斥，至少给一种变换；只给 rotate/flip/auto-crop 时目标尺寸为变换后的源显示尺寸；`crop` 公式 `k=max(W/w,H/h)`、`x=round((sw-W)*fx)`、`y=round((sh-H)*fy)`；`pad` 用 `k=min` 居中补 `--background`；`blur` 背景 `scale=...:increase,crop,boxblur=20:2` + 前景 `scale=...:decrease` 居中 overlay；`--auto-crop` 检测框与整帧一致或无结果时 warning 并视为未裁剪。
- 变速（`media.speed`）：`factor` 须在 0.25–4 内有限数，否则 `USAGE_INVALID`；`setpts=PTS/factor`；`--audio keep` 时用多级 `atempo`（0.5–2.0）达到 factor；`expected_duration=源时长/factor`，实测偏差 >0.3s warning。
- 文字叠加（`media.text-overlay`）：`--text`/`--text-file` 互斥必选且文本非空；文本写临时 `overlay.txt`、字体文件复制到临时目录，`drawtext` 用 `textfile/fontfile/fontsize/fontcolor/borderw/bordercolor/line_spacing/x/y`，`--box` 追加 `box=1:boxcolor=...:boxborderw=...`，`--range` 追加 `enable='between(t,start,end)'`；`--font` 接受字体族名或字体文件路径，缺字体 `DEPENDENCY_MISSING`。
- 响度归一（`media.normalize-audio`）：输入须有音轨否则 `NO_AUDIO`；`loudnorm` 校验 `target-lufs`/`true-peak`/`lra` 范围；`peak` 先 `volumedetect` 测 `max_volume`，静音（≤-90 dB）或不可测时 warning 且 `applied_gain_db=null`；视频源且 `--out` 非 `.wav` 输出视频流拷贝 + AAC 192k，否则输出 WAV；音频源 `--out` 必须 `.wav`；视频流拷贝失败报 `MEDIA_FAILED`。
- 淡入淡出（`media.fade`）：四项时长非负有限且不能全 0；`--color` 支持颜色名或 `#RRGGBB`；淡变时长超过源时长报 `INPUT_RANGE`；无音轨源仅请求音频淡变报 `NO_AUDIO`，同时有视频淡变则 warning 并忽略音频淡变；仅音频淡变时 `-c:v copy`，否则 H.264 crf20 + AAC 192k（无音轨 `-an`）。
- 画中画（`media.pip`）：`--overlay` 仅接受视频或图片；叠加尺寸 `ov_w=even(max(2,min(W,round(W×width_ratio))))`，高按比例取偶且不超过主视频高；`filter_complex` 用 `format=rgba,scale,colorchannelmixer=aa=opacity` 后 `overlay=...:eof_action=pass,format=yuv420p`；保留主视频音轨，叠加素材音轨忽略并 warning；输出 H.264 crf20 + AAC 192k。
- 图片幻灯片（`media.slideshow`）：每张图 `-loop 1 -framerate 25 -t <duration> -i`，逐路 `scale=W:H:force_original_aspect_ratio=decrease,pad=W:H:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=<fps>,format=yuv420p` 后 `concat=n=N:v=1:a=0`；有 `--audio` 时追加 `[N:a:0]apad[aout]`、`-map [outv] -map [aout] -t total -c:a aac -b:a 192k -ar 48000`，无音频 `-an`；输出 H.264 crf20。
- 视频转 GIF（`media.gif`）：`-ss start -t (end-start) -i source -vf "fps=...,scale=width:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=<colors>[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5" -loop 0 -an`；输出须 `.gif`，失败报 `MEDIA_FAILED`。
- 字幕重定时（`media.subtitle-retime`）：输入按 `subtitle_parse` 同口径解析；`--map` 与 `--offset/--scale` 互斥；重定时后按 `round_time` 取 3 位小数，出现 `start<-0.001`、`end<=start` 或与上一句重叠（`start < prev_end - 0.0005`）报 `INPUT_RANGE`（`details.index/reason`）；`-0.001<=start<0` 钳为 0；`.json` 输出 transcript（`source` 为输入绝对路径、`duration=null`），`.ass` 复用统一 ASS 模板（1280×720、Arial 48 白字底部）。
- 转码增强（`media.transcode`）：`--target-size-mb` 时 `video_bps = 目标字节×8/源时长 − 音频码率`（`aac` 128000，`copy` 取源音轨 `bit_rate` 或 128000 兜底；无音轨不减），`video_kbps = floor(video_bps/1000)` 且须 ≥50；两遍 `libx264 -b:v <k>k -pass 1/2 -passlogfile x264pass`（passlog 放临时目录，pass 1 输出 `-f null -`）；`--rotate/--flip` 在 scale 前追加 `transpose=1`（90）/`transpose=1,transpose=1`（180）/`transpose=2`（270）与 `hflip`/`vflip`；`--rotate 90/270` 先交换显示宽高再计算缩放。
- 音频提取增强（`media.audio-extract`）：`--format original` 取源音轨采样率（缺失回退 48000 并 warning）、默认沿用源声道数；`--channels stereo` 强制 `-ac 2`，`mono` 强制 `-ac 1`；输出始终 `pcm_s16le` WAV。
- 音轨替换增强（`media.replace-audio`）：`--loop` 时输入加 `-stream_loop -1`，滤镜链先 `atrim=duration(视频时长),asetpts=PTS-STARTPTS` 再 `loudnorm? → volume` 再 `afade`；非 loop 为 `loudnorm? → volume → apad → atrim → asetpts → afade?`；淡变只作用新音频分支，mix 时新音频分支先 `atrim` 到视频时长再与原声 `amix`。
- 顺序铺轨（`media.audio-assemble --sequential`）：items 仅允许 `audio/tempo`；首项 `start_frame=0`，之后每项起点为前一项 `end_frame`；不排序（保持 items 原序）、不做重叠检查；`--duration` 超长检查与静音补齐同默认模式。