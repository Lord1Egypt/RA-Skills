# MCP 工具说明

按制作环节选择小题工具。模型、素材要求和可选参数按当前工具定义检查。

## 素材理解与上传

| 任务 | 具体工具 | 关键参数与边界 |
| --- | --- | --- |
| 图片内容理解 | `mcp__ai_tool_center__analyze_image` | 顶层 `image_url`，需可访问的HTTP(S)图片；不是坐标OCR |
| 视频视听理解 | `mcp__ai_tool_center__analyze_video` | 顶层 `video_url`，实际公开视频资源，不是帖子页面；当前大小限制50MB |
| 技术信息 | `mcp__ai_tool_center__analyze_media` | `request.media_type`及local_path/media_url/object_key/image_base64之一；只返回技术元数据，不代表视听质检 |
| 图片文字坐标识别 | `mcp__ai_tool_center__recognize_image_text_direct` | 按实时Schema传图片来源；需要文字坐标时才使用，不把图片分析当OCR |
| 本地图片上传准备 | `mcp__ai_tool_center__prepare_image_upload` | 顶层 `file_paths`、`system`，最多16张；由受控上传接口确认成功后才使用 image_url |
| 本地音视频上传准备 | `mcp__ai_tool_center__prepare_media_upload` | `request.file_paths`、`request.system`；准备阶段不传输文件，核实受控上传成功后使用 object_key |
| 直接上传 | `mcp__ai_tool_center__direct_upload_media` | `request.media_type`及来源字段；返回实际object_key/media_url，仅在后续确需上传时调用 |

远程MCP不一定能直接读取当前电脑路径。实际local_path上传失败时可改用已注册上传准备工具，由宿主受控上传接口处理指定文件；不能假定一条绝对路径在服务器上也存在。目标或文件范围无法核实时停止上传并说明原因。

本地图片供generate_image参考时按其定义使用prepare_image_upload完成上传。对话图片的Base64可交给支持该输入的元数据／OCR工具，但不能把Base64传给只支持URL的analyze_image。

### 视频分析前压缩

视频大小未知或超过analyze_video限制时：

```json
{"request":{"video_url":"<实际视频资源URL>","max_output_size_mb":47,"delete_source_on_success":false}}
```

提交工具为 `mcp__ai_tool_center__submit_video_target_size_compression`，也可使用 `cos_object_key` 代替video_url，两者按Schema二选一。查询 `mcp__ai_tool_center__get_video_target_size_compression`，参数为 `request.job_id`。成功后使用返回download_url调用analyze_video；失败不得继续使用未知大小资源冒充符合要求。压缩不等于自动分段。

## 图片、视频和声音制作

| 任务 | 工具 | 核心参数／返回 |
| --- | --- | --- |
| 生成图片 | `mcp__ai_tool_center__generate_image` | `request.model`、`request.items[].prompt`，参考图放items[].images，尺寸size按模型；当前每次最多9项，同次需求在范围内合并 |
| 生成视频 | `mcp__ai_tool_center__generate_video` | `request.model`、`prompt`，duration/ratio/resolution及images/videos/audios按所选模型；返回job_id |
| 查询生成视频 | `mcp__ai_tool_center__get_video_generation` | 顶层job_id；沿用真实生成ID，succeeded且返回实际视频资源才算成功 |
| 配音 | `mcp__ai_tool_center__generate_speech` | `request.text`或roles，使用实际可用voice_id；可按定义调整language/speed/volume/output_format |
| 背景音乐／歌曲 | `mcp__ai_tool_center__generate_music` | `request.mode`、prompt／lyrics、duration_seconds、candidate_count；续查按实际返回及resume_task_id定义，不重建同一任务 |

模型、尺寸、参考数量、时长和输出格式按当前工具定义检查。

未提供voice_id时，按工具要求查询当前官方音色列表并选择，不猜ID。长文本需依据当前工具实际支持处理，不虚构“长文本TTS”工具名。音乐当前bgm模式需prompt，支持30—120秒；song需prompt或lyrics，支持30—240秒。具体参数与返回仍以调用时定义为准，短音效不走音乐生成。

视频总时长不超过所选模型单次上限时，遵守工具的一次生成要求；超过时按上限和每段最小时长安排。连续承接才引用上一段成功资源，独立镜头不强制串行。

## 云端剪辑与文字叠加

`mcp__ai_tool_center__submit_media_timeline` 用真实COS素材进行裁剪、拼接和多轨渲染。关键参数：

- `request.assets[]`：id、object_key，可选kind；object_key必须来自实际存储结果。
- `request.clips[]`：asset_id、source_start/source_end、timeline_start等，按需要设置speed、volume、画面布局和转场。
- `request.text_clips[]`及`text_styles[]`：文本、起止时间、位置与样式；支持文字叠加不等于自动识别语音或自动字幕对齐。
- `request.output_key`、output_format、canvas_width/canvas_height：独立输出位置和成片规格，不覆盖原素材。

查询工具为 `mcp__ai_tool_center__get_media_timeline_result`，传 `request.task_id`。提交会等待一段时间，超时只表示本次等待结束，继续查询同一任务，不重复渲染。

## 状态、失败与恢复

使用structuredContent或解析文本JSON，不把两份同一结果重复计数，不推断工具自动生成了同名本地JSON。检查MCP isError、实际业务状态与每项结果；批量中部分失败要保留已成功资源。

生成视频按工具建议约10秒查询已有job_id，持续执行任务时同步向用户报告关键进展；长时间无变化或错误时记录当前状态、ID和可继续步骤，不无限忙轮询，也不以提交新任务替代查询。用户已明确要成片且任务正常处理中，应继续推进，不能拿pending编号当最终交付。

认证、余额与连接错误按主文专门规则处理；其他错误只说明实际失败阶段。修复输入后仅重试受影响部分；提交结果不明时先确认是否已创建任务，避免重复产物。保留真实任务和素材对应关系，不输出内部供应商账号、密钥或无关元数据。

## 多语言本地化：转写、字幕与音轨分离

按所需交付选择对应工具。

| 任务 | 提交工具与参数 | 查询工具与参数 |
| --- | --- | --- |
| 音视频语音转写 | `mcp__ai_tool_center__submit_media_text_extraction`，`request.object_key`、`mode="asr"`，可选language | `mcp__ai_tool_center__get_media_text_extraction`，`request.task_id` |
| 已烧录字幕识别 | 同一提取工具，`mode="burned_subtitle"`，使用真实视频object_key | 同一提取查询工具，沿用返回task_id |
| 人声／背景声分离 | `mcp__ai_tool_center__submit_audio_separation`，`request.object_key`，按任务选择mode，可选codec/output_prefix | `mcp__ai_tool_center__get_audio_separation`，`request.job_id` |

语音转写示例：

```json
{"request":{"object_key":"<实际音频或视频对象键>","mode":"asr"}}
```

人声／背景声分离示例（用户要求或已明确接受该处理时）：

```json
{"request":{"object_key":"<实际音频或视频对象键>","mode":"vocal_background"}}
```

分离模式支持dialogue、vocal_background、vocal_accompaniment、music_stems，按当前任务与实时定义选择，不默认输出所有音轨。只有用户明确需要分离或多轨导出时调用；本地化前可将分离作为具体处理方案说明，已有授权不重复询问。

两种提交工具可能自动等待较长时间；返回处理中或超时后分别用对应ID续查，不混用task_id与job_id，也不重建任务代替查询。语音／字幕提取成功可能返回文本、时间码及SRT/VTT/ASS，应读取实际返回文件或内容；音轨分离成功后使用真实输出object_key，不猜文件名或假称完全无残留。

转写需核对数字、术语、说话人和分句；烧录字幕识别不等于擦除旧字幕，也不能保证原画面已本地化。分离后的音轨需听检，不能仅凭任务成功判断背景干净。
