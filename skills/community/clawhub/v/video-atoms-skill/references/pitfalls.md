# 误用速查

按“用户说法 → 易错点 → 正确做法”查用。核心原则：技术事实由确定性原子测得，是否剪、剪哪段、怎么编排由 Agent 结合语义判断。

| 用户说法 / 场景 | 易错点 | 正确做法 |
| --- | --- | --- |
| “帮我把口播气口剪掉” | 以为存在气口检测/口播切片专属原子 | 把气口当句级/语音区间间隔：`media.subtitle-parse` → `intervals.extract` → `intervals.calc --op gaps` → 按语义筛选保留段 → 循环 `media.extract-range`，再 `media.concat` 拼成新片或交外部编辑器 |
| “检测到黑帧/静音就删掉” | 把检测证据当删减决定 | 检测只产出事实；由 Agent 按意图判断，需要时用 `intervals.calc --op subtract` 等推导保留区间 |
| “把区间列表当时间线继续剪” | 把 `intervals.json` 当编辑时间线 | `intervals.json` 只是坐标数据，不含轨道/顺序/输出时间轴；按顺序成片用 `media.extract-range` + `media.concat`，要转场/特效/多轨编排时交外部编辑器 |
| “加字幕” vs “提取字幕” | 把“给视频加字幕”误用成 `media.subtitle-extract`，或以为要交编辑器 | 把字幕压进画面用 `media.burn-subtitles`（SRT/ASS）；提取视频里已有的内嵌字幕流才用 `media.subtitle-extract` |
| “要拼接/加水印/换音轨，交编辑器吧” | 以为本 Skill 不能做任何成片处理 | 单步成片有原子：`media.concat` 拼接、`media.burn-subtitles` 烧字幕、`media.watermark` 图片/文字水印、`media.replace-audio` 替换/混合音轨、`media.audio-assemble` 多句配音按给定时间表铺轨；按需组合即可直出，只有转场/特效/时间线式编排才交外部编辑器 |
| “字幕转配音后怎么对齐画面 / 多句配音合成一条音轨” | 以为 `media.audio-assemble` 会生成配音（TTS）或自动按语义对位，或把 `--out` 写成 `.mp3` | TTS 在 Skill 外生成；每句起点、`tempo`（0.5–2.0）与 `--duration` 由你按成片节奏决定并写进 items JSON（相对路径按 items 文件目录解析）；`audio-assemble` 只做铺轨/补静音/按倍率 `atempo`，重叠或超出 `--duration` 报 `INPUT_INVALID`；输出须 `.wav`，再交 `media.replace-audio --mode replace` |
| 对 `media.concat` 默认 `auto` 期待一定流拷贝 | `auto` 在输入参数不一致时会自动重编码并 warning；需要强制流拷贝时用 `--mode stream_copy`（不一致报 `INPUT_INVALID`，`details.mismatches` 列差异） | 拼接前 `media.probe` 看尺寸/fps/音轨；需要留证时加 `--manifest` 写 `concat_manifest.json`；输出时长偏差超 `max(0.3s, 2%)` 会 warning，抽查结果 |
| `media.replace-audio --mode mix` 遇源无音轨 | 以为会报错或结果无声 | 源无音轨时 `mix` 自动退化为 `replace` 并 warning；新音频无音轨才报 `NO_AUDIO`；`--mode replace` 视频流直接拷贝、音频按源时长裁齐/补静音 |
| `media.transcode` 目标体积或旋转/翻转参数用错 | `--target-size-mb` 须 >0，按 `1 MB=1024×1024 字节` 估算两遍码率；扣除音频码率后视频码率 <50 kbps 报 `USAGE_INVALID`；指定后 `--crf` 被忽略（summary `crf=null`）；`--rotate` 仅 90/180/270 顺时针，90/270 会交换显示宽高再按 `--max-height` 缩放；`--flip` 仅 h/v/hv（先旋转后翻转） | 目标体积过小先调大或降低分辨率/缩短时长；旋转翻转与画幅重构（`media.reframe`）二选一即可；`target-size` 是码率估算，编码器实际体积可能有偏差，成功后核对文件大小 |
| `media.audio-extract` 想保留原采样率却用了 `wav16k`，或仍传 `--format copy` | `wav16k/wav48k` 会重采样为 16k/48k；`original` 保留源采样率（声道默认源声道，可 `--channels mono/stereo` 覆盖）；不提供 `copy` 格式（保留原音轨走 `media.transcode --audio copy`） | 要 ASR 喂 `wav16k`；要保留原音质/立体声用 `--format original`（仍为 PCM 16-bit WAV）；源无音轨报 `NO_AUDIO` |
| `media.replace-audio` 淡入淡出/循环/归一怎么作用 | `--fade-in/--fade-out` 只作用于新音频，in+out 超过视频时长报 `INPUT_RANGE`；`--loop` 用 `-stream_loop -1` 把短音频循环铺满视频；`--normalize` 先对（循环截断后的）新音频做 `loudnorm -16 LUFS/TP -1.5/LRA 11/48kHz`，再乘 `--new-volume` 与淡变；`mix` 时淡变仍只作用新音频分支 | 换 BGM 建议组合 `--loop --fade-in --fade-out --normalize`；想保留原声只降新音频用 `--mode mix --new-volume`；淡变时长不能长于视频 |
| `media.audio-assemble --sequential` 的 items 仍写了 `start` | 顺序模式每项只允许 `audio` 与可选 `tempo`，出现 `start` 或未知键报 `INPUT_INVALID`；首项从 0 开始，之后每项起点为前一项结束；按数组原序铺轨、不排序、不做重叠检查；summary `sequential=true` | 只想按顺序首尾相接时用 `--sequential` 并从 items 删掉 `start`；需要固定落点/留气口仍用默认模式写 `start`；`--duration` 语义相同（不足补静音、超出报 `INPUT_INVALID`） |
| `media.watermark` 同时传 `--image` 和 `--text` 或都不传 | 报 `USAGE_INVALID`（退出码 2） | 图片水印与文字水印二选一互斥必选；位置仅支持 `top-left/top-right/bottom-left/bottom-right/center`，透明度 0–1 |
| “生成剪映草稿 / 对接编辑器 / 做预览页” | 以为本 Skill 提供编辑器适配器、草稿读写或静态预览页 | 只提供原子与证据；编辑器由 Agent 自行对接，读图预览用 `media.frames`/`media.contact-sheet`；不生成草稿、时间线对象或预览页 |
| “剪得精确一点”却使用默认流拷贝 | 默认 `stream_copy` 按关键帧对齐，可能外扩，不保证帧级精确 | 用户要求精确/按帧/卡点时显式 `--mode reencode`；需要留证时加 `--manifest` 并用 `cut.verify` 校验 |
| 对流拷贝产物要求“误差 ≤1 帧” | 把外扩误判失败，或错误套帧漂移阈值 | 流拷贝按关键帧覆盖口径校验（覆盖请求区间且起点对齐关键帧，漂移仅记录）；精确帧漂移校验用 `reencode`；VFR 用时间容差 |
| 用户只说“帮我剪一下/去掉废片” | 意图模糊却擅自大范围删除或重排 | 先询问标准或给保守默认并说明；证据不足时保持原样，不臆造判断 |
| 把平台 ASR 结果直接当标准 transcript | 字段/顺序/重叠未校验，下游区间运算出错 | 先交给 `media.subtitle-parse` 标准化并校验；无音轨/无字幕按 `NO_AUDIO`/`INPUT_INVALID` 提示处理 |
| 让本 Skill 直接调用 ASR/VLM/LLM 或联网翻译 | 越出确定性红线，结果不可复现 | 语音识别与视觉理解由平台/Agent 完成；本 Skill 只做测量、抽帧图片、字幕解析与区间运算 |
| 没有 ffmpeg/依赖就直接开跑或静默换方案 | 报错不清晰或产出假结果 | 先跑 `ops doctor` 看缺失项与安装 hint；缺依赖报 `DEPENDENCY_MISSING`/`ENCODER_MISSING`，不静默降级 |
| 覆盖已有输出或改源文件 | 未传 `--force` 报 `OUTPUT_EXISTS` 就反复试，或覆盖源素材 | 源文件永远只读；产物换新路径；确认要覆盖时才显式 `--force` |
| 手工修改原子 JSON 再交给下游 | 破坏统一契约，导致 `evidence.merge`/`intervals.extract` 报 `INPUT_INVALID` | 不改原子产物；用 `detect.run --checks/--skip` 选检测项、`evidence.merge` 合并、`intervals.*` 做区间运算 |
| 期望 Skill 生成草稿/预览页或一键整片流水线 | 本 Skill 不做时间线式合成渲染，也没有固定主流程 | 成片用单步原子按需组合直出（裁段→`media.concat`→`media.burn-subtitles`→`media.watermark`→`media.replace-audio`，见 `references/workflows.md` 组合 G）；转场/特效/多轨编排交外部编辑器 |
| `cut verify` 失败后仍期望报告文件存在 | 校验失败时报告不会被写出 | 失败退出码 5 `VERIFY_FAILED`，完整逐条结果在 `details`；修正清单或重新裁切后再校验 |
| 在 `--config` 塞自定义键或以为改默认永久生效 | 报 `CONFIG_INVALID` 或误以为全局默认已改 | `--config` 只接受 `references/atoms.md` 列出的键，仅对当次调用生效；要改默认先按治理流程记录 |
| 对 VFR 素材按 CFR 帧号硬裁/硬校验 | 帧号换算失真 | 看 `media.probe` 的 `vfr=true` 与 warning；检测时间按源帧 PTS 对齐，裁切/校验按时间口径；VFR 无 fps 时校验报 `INPUT_INVALID` |
| 长篇粘贴原子输出 JSON 作为交付 | 用户难以使用，关键信息被淹没 | 交付绝对路径 + 关键摘要 + warnings；细节让用户按路径读文件或按需摘录 |
| 把 `media.extract-ranges` 当成“自动挑最佳片段/时间线批量编排” | 它只按 Agent 给定的 `intervals.json` 机械执行，不决定取舍；非法或空区间列表报 `INPUT_INVALID`（`details.errors`），越界报 `INPUT_RANGE` | 先用 `intervals.validate` 校验区间列表；批量失败会中止并清理本次新产出（不删运行前已存在文件），修正后 `--force` 重跑；默认输出 `<prefix>_000.mp4…` 与 `<out-dir>/cut_manifest.json`，可直接 `cut.verify --manifest` |
| `media.reframe` 既传 `--aspect` 又传 `--size`，或传奇数 `--size`、只传 `--fit` 不传变换 | 报 `USAGE_INVALID`；只传 `--fit`/`--focus` 没有任何变换会报缺变换参数 | `--aspect`/`--size` 二选一；`--size` 宽高须为 ≥2 偶数；至少给 `--aspect/--size/--rotate/--flip/--auto-crop` 之一；`--focus` 各值 0–1 仅 crop 使用；`--auto-crop` 无黑边时 warning 且视为未裁剪 |
| 期待 `media.reframe` 自动识别人脸/主体做智能构图 | 不提供自动主体跟踪或智能构图；`--focus` 只是裁剪窗口相对位置 | 先抽帧看图判断主体位置，再决定 `--fit`（crop/pad/blur）与 `--focus`；不要臆造焦点 |
| `media.speed --factor` 超范围或想直接变调 | `factor` 须在 0.25–4 内有限数（否则 `USAGE_INVALID`）；`--audio keep` 用 atempo 链同步变速，无音轨会 warning 且输出无音轨 | 明确要保留还是丢掉声音（`--audio keep\|drop`）；检查 `summary.expected_duration` 与实测 probe，偏差 >0.3s 会 warning |
| `media.text-overlay` 同时传 `--text`/`--text-file`、文本全空白、或颜色/透明度非法 | 互斥必选；空文本、颜色非法、`--outline` 超出 0–10、`--opacity`/`--box-opacity` 超出 0–1 报 `USAGE_INVALID`；文本文件缺失 `INPUT_NOT_FOUND`；缺字体 `DEPENDENCY_MISSING` | 短文案用 `--text`、多行用 `--text-file`（UTF-8）；`--range` 越界报 `INPUT_RANGE`；`--font` 可传族名或字体文件路径；文案/时段/位置/底框由你或用户决定 |
| `media.normalize-audio` 把音频输入输出成 mp4，或源无音轨 | 音频输入 `--out` 必须 `.wav`（否则 `USAGE_INVALID`）；无音轨报 `NO_AUDIO`；视频源流拷贝到不兼容容器报 `MEDIA_FAILED` | 视频源非 `.wav` 输出=视频流拷贝+AAC 192k（不改视频编码）；要纯音频或容器不兼容时 `--out` 用 `.wav`；`peak` 模式静音/不可测会 warning 且 `applied_gain_db=null`；目标值越界（lufs[-70,-5]、true-peak[-9,0]、lra[1,50]、peak-db[-30,0]）报 `USAGE_INVALID` |
| `media.burn-subtitles --style native` 配 SRT 或同时传样式参数 | `native` 仅限 `.ass`，SRT 报 `USAGE_INVALID`；样式由 ASS 文件决定，传与默认不同的 `--font/--font-size/--font-color/--outline/--position` 报 `USAGE_INVALID` | 想保留原 ASS 样式用 `--style native` 且不传样式参数（summary 样式字段为 null）；要统一风格或处理 SRT 用默认 `--style unified` |
| 对已内嵌硬字幕/标题的成片源再次烧字幕 | 源成片已有画面内字幕时再烧一份会在画面出现双份字幕（不是烧录失败） | 直出优先用未烧字幕的原始素材；只能拿到已烧字幕成片时先抽帧确认，避免重复烧同一份字幕；去硬字幕/SRT 换字不在本 Skill 能力内 |
| `media.watermark --range` 超出源时长或以为 `--range` 会裁剪视频 | 水印 `--range` 只控制显示时段，不裁剪视频；超出源时长报 `INPUT_RANGE` | 用源时长内区间（`media.probe` 确认 `duration`）；未传 `--range` 时 `summary.range=null`；需要实际裁剪片段用 `media.extract-range`/`media.extract-ranges` |
| `media.fade` 四项时长全 0、传负值，或淡变时长超过源时长 | 全 0/负值报 `USAGE_INVALID`；`video-in+video-out` 或 `audio-in+audio-out` 超过源时长报 `INPUT_RANGE`；无音轨源仅请求音频淡变报 `NO_AUDIO` | 至少给一项 >0 时长且 in+out ≤ 源时长；仅音频淡变时视频流拷贝（源需有音轨）；同时请求视频淡变时无音轨会 warning 并忽略音频淡变；颜色用颜色名或 `#RRGGBB` |
| `media.pip` 把音频当 `--overlay`、`--width-ratio`/`--opacity` 越界，或以为会混入叠加素材声音 | `--overlay` 仅接受视频或图片（音频报 `INPUT_INVALID`）；`width-ratio` ∈ (0,1]、`opacity` ∈ [0,1]、`margin` ≥0 否则 `USAGE_INVALID`；输出只保留主视频音轨，叠加素材音轨被忽略并 warning | 先把需要的声音混进主视频音轨（如 `media.replace-audio --mode mix`）再做画中画；叠加尺寸自动取偶且不超过主画面；图片会循环铺满主视频，叠加视频结束后显示主画面 |
| `media.slideshow` 的 items 写错结构、相对路径或配乐无音轨 | items 须非空数组，每项只允许 `image`（必填）与 `duration`（可选 >0），未知键/空数组报 `INPUT_INVALID`；相对路径按 items 所在目录解析，缺图 `INPUT_NOT_FOUND`、不可解码 `INPUT_INVALID`；`--audio` 无音轨报 `NO_AUDIO` | items 示例 `[{"image":"a.jpg","duration":3.0},{"image":"b.jpg"}]`；不传 `--size` 时画布取首张图尺寸并取偶；图片列表顺序/每张时长/配乐由你按内容决定；输出 H.264/AAC mp4 |
| `media.gif` 的 `--out` 不是 `.gif` 或期望带声音 | `--out` 须 `.gif`；GIF 无音轨（`-an`）；`--fps` 1–50、`--width` ≥2、`--colors` 2–256 越界报 `USAGE_INVALID`；`--range` 越界 `INPUT_RANGE` | 从视频截动图先用 `--range a:b`（不裁剪源）；需要体积更小就降 `--width`/`--fps`/`--colors`；需要声音或精确剪辑走 `media.extract-range` 再转其他格式 |
| `media.subtitle-retime` 同时传 `--map` 与 `--offset/--scale`、或期望它自动修掉重叠 | `--map` 与线性参数互斥，三者至少给一项（否则 `USAGE_INVALID`）；`--offset` 可负但重定时后 `start<-0.001` 报 `INPUT_RANGE`；`--scale` 须 >0；`--map` 须仅含 `points` 对象且 from/to 分别严格递增（否则 `INPUT_INVALID`）；`end<=start` 或相邻句重叠报 `INPUT_RANGE` | 整体平移/缩放用 `--offset`/`--scale`；分段调整用 `{"points": [[from,to],...]}`；输出扩展名决定格式（`.json` 为 transcript，`.ass` 为 1280×720 统一白字底部样式）；出现 `INPUT_RANGE` 时调整偏移/倍率/锚点，不要手工伪造结果 |