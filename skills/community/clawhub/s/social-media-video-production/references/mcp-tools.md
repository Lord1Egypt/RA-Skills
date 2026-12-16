# 小题媒体工具契约


## 上传和素材标识

- `direct_upload_media`：需要可复用URL或COS object_key时使用。当前请求为request，含media_type，按实际来源选local_path、media_url、image_base64或object_key。只上传任务相关且已获授权的素材。
- `prepare_media_upload`：请求request.file_paths与system，返回准备参数。核实文件和目标后，经宿主受控接口上传，确认成功才用返回素材标识。无受控上传能力时使用可用的直接上传路径或请用户提供可访问素材。
- image_url、video_url和COS object_key不是同一种标识。object_key必须来自实际结果或上传，不能猜测、截断URL或编造。
- MCP返回内容就在工具响应中，不假设本地自动出现同名JSON文件。

## 图片、理解与元数据

- 图片生成 `generate_image`：当前为request.items（每项prompt，可选images）、request.model、可选request.size；同需求同尺寸批量提交，单次最多项数按schema。逐项核对结果，保留成功项。
- 理解使用当前 `analyze_image` / `analyze_video` 或其它实际可用媒体分析工具。按工具输入要求使用URL或上传；不得把本地路径当公开链接。
- 精确像素、音轨、实际时长等需媒体元数据能力；视觉估算和生成请求只能作参考。OCR与视觉理解不等于像素或媒体信息读取。

## 视频提交和查询

提交：`generate_video({request: ...})`。当前request包含model、prompt，可选duration、ratio、resolution、images、videos、audios。不要添加当前schema没有的seed、fps、audio开关或face_binding。

模型选择以需求、用户指定与实际支持为准。原路线偏好MiniMax-H3且当前支持时可沿用；它当前要求resolution为768P或2K，纯文生视频还需具体ratio。其它模型的时长、分辨率大小写、参考数量及输入限制不可照搬。

当前时长声明：MiniMax-H3为4—15秒；Seedance 2.0为4—15秒或接口允许的自动值；Seedance 2.5为4—30秒或自动值；Wan 3.0为2—30秒或自动值。自动值语义与编辑限制需读实际schema，不能用它规避目标时长检查。

**生成段不等于分镜节拍。** 总时长未超所选模型单次上限时一次完整生成；超上限尽量按最大合法长度分段，尾段不能短于最短值。例如H3目标16秒可规划12+4秒，而不是15+1秒。分镜内部仍能保留多段时间码和镜头动作。

连续续写、同场景动作接续才等待上一段成功并引用其video_url；模型不支持视频参考时使用经真实工具提取的末帧。独立新场景、硬切镜头不引用无关上一段，不把上一段任务ID当参考视频。

提交成功只获得job_id，不代表成片成功。持久化实际job_id与段落映射，使用 `get_video_generation({job_id: ...})` 查询；当前建议约10秒间隔，后续以工具提示为准。处理中继续查询，不重新调用generate_video。会话续接先查原ID。

仅状态succeeded且取得真实视频结果后可进入合成；failed保留错误原因，按恢复规则决定是否重试。查询失败或超时不等于生成失败，先恢复查询。用户暂停则保留任务状态并说明已提交任务是否仍在服务端运行，不假称已取消。

## 配音、音乐与音效

- `generate_speech`：只做TTS。request中使用text或roles，voice_id须来自当前模型已授权的真实音色。当前工具要求未指定时核对其指向的官方音色列表；这是工具要求的音色资料查阅，不是绕过MCP生成。没有合法可确认音色时补资料或报告缺口，不猜ID、不声称克隆声音。
- `generate_music`：request含mode、prompt或lyrics、duration_seconds，可选candidate_count。当前bgm支持30—120秒，song支持30—240秒；10秒广告需要更长音乐再按能力裁切，不能传非法10秒BGM时长。默认一个候选，不无故生成多份。
- 音乐processing且有task_id时，按该工具规定用request.resume_task_id恢复查询，不新建歌曲。输出格式以真实返回为准。
- 短音效使用当前实际音效工具；generate_music不是音效工具。未暴露时使用已有授权音效或标缺口，不造一个generate_audio别名。
- 提示词要求“静音”不保证无音轨；取得结果后检查，必要时合成去音。对白/旁白/BGM/音效各有唯一来源，避免原生对白与新配音重叠。

## 时间线合成

`submit_media_timeline` 当前请求request：

- assets：实际素材清单，每项id与object_key，必要时kind；素材必须已在工具可访问的COS内。
- clips：asset_id引用assets.id，按需要填写source_start/source_end、timeline_start、speed、volume、图层和布局；时间单位以schema为准，当前时间字段为秒。
- text_clips与text_styles：按真实字幕时间叠加文字；只是文字合成能力，不代表自动转写或自动对齐。text_clips.style_id须存在于text_styles。
- canvas_width/canvas_height：目标画布；output_key使用本任务唯一输出路径，避免覆盖；output_format只选当前支持格式。
- ducking等字段仅在有明确旁白段落时按真实时间填写；不能照搬FFmpeg滤镜字符串。

提交前检查资产引用、时长边界、合法裁切、同轨顺序与声音策略。append_after_previous和显式timeline_start择一组织，避免意外空白；多轨叠加与同时起播仅在设计需要时使用。

该工具可能自动轮询；若仍处理中，使用真实task_id调用 `get_media_timeline_result({request:{task_id:...}})`。不把视频生成job_id传给合成查询，也不因等待超时重提时间线。任务成功且最终媒体可用才称“合成完成”。
