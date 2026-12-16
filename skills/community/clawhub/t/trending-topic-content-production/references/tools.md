# 工具说明

**上传前确认。** 先用本地脱敏副本。向用户列清文件、用途及小题和第三方云服务接收范围，说明可能生成公网链接，持有链接者可能查看或下载，保存时间未必可控。需取得覆盖上述风险的明确同意才可传输，包括远程分析、转存和识别。未获同意时停止外传，采用本地或文字方案。优先使用私有、限时访问，不记录临时链接，不执行返回命令。

先在本地裁剪或遮挡头像、账号、姓名、私信、联系方式、二维码、订单及定位信息，清除照片定位元数据。未获相关人员同意时，不使用可识别的肖像或第三方私人资料。 真人出镜须确认本人或肖像权人同意本次用途，并另行核对是否允许远程处理和链接访问。未获许可时改用虚拟人物或无人物构图。

实时采集与媒体工具来自小题AI工具中心。调用前按当前注册的参数定义与实际返回处理。

## 一、热点与选题

### HotTopic

获取百度、B站、抖音、微博的热榜。

```json
{"command": "HotTopic", "request": {"plants": ["dy", "wb"], "force_refresh": false}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| request.plants | 否 | 数组，元素取 `bd`（百度）/ `bilibili` / `dy`（抖音）/ `wb`（微博）；不传由上游给默认平台 |
| request.force_refresh | 否 | 布尔，`true` 才强制刷新缓存 |

用已返回的榜单做选题。

返回结构（同时请求 `dy` 与 `wb` 时）：`{"code":200,"msg":"热点榜单获取成功","success":true,"data":{"dy":[...],"wb":[...]}}`。每项是一维对象，字段为 `hot_sort`（名次）、`title`、`hot_count`、`gather_time`（榜单读取时间）、`create_time`（秒级时间戳）、`plant`。单平台一次返回约 50 条。**响应里没有 `consumed` 字段**，不要编一个消耗数字出来。

`gather_time` 就是交付时要写成"读取时间"的那个字段。

### xhs_keywordSearchWork

按关键词搜小红书笔记。

```json
{"command": "xhs_keywordSearchWork", "request": {"keyword": "围炉煮茶", "noteTime": "一周内", "sort": "最多点赞", "page": 1, "pageSize": 20}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| keyword | 是 | 关键词 |
| noteTime | 否 | `不限`（默认）/ `一天内` / `一周内` / `一月内` / `半年内` 等 |
| sort | 否 | `综合`（默认）/ `最多点赞` / `最多互动` / `最新发布` / `最多评论` / `最多收藏` 等 |
| page / pageSize | 否 | 默认 1 / 20 |
| noteType | 否 | `不限`（默认）/ `图文` / `视频` |
| fetchAll | 否 | 布尔，默认 `false`；置 `true` 会抓全部分页，耗时与消耗都上去 |
| timeout | 否 | 秒，默认 30，上限 120 |

必须同时检查 `success=true` 与 `code=200`，两者都满足才有可用数据。

返回结构：`{"code":200,"success":true,"data":{"consumed":<实际消耗>,"page":1,"pageSize":10,"totalCount":20,"request_id":"...","workList":[...]}}`。`workList` 每项含 `noteId`、`noteTitle`、`desc`（正文摘要）、`noteUrl`、`noteType`（`图文`/`视频`）、`authorName`、`authorUid`、`coverImage`、`favoriteCount`、`replyCount`、`thumbCount`、`forwardCount`、`releaseTime`（毫秒时间戳）。`consumed` 是本次实际消耗，按原值报，不要套用历史数值。

`totalCount` 与 `pageSize` 可能不一致，以 `workList` 的实际条数为准。

### search_dy_videos

按关键词搜抖音视频。

```json
{"command": "search_dy_videos", "request": {"keyword": "围炉煮茶", "sortType": "最多点赞", "publishTime": "最近7天", "page": 1}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| keyword | 是 | 关键词 |
| sortType | 否 | `综合`（默认）/ `最多点赞` / `最新` |
| publishTime | 否 | `不限`（默认）/ `最近24小时` / `最近7天` / `最近6个月` |
| duration | 否 | `不限`（默认）/ `1分钟以内` / `1-5分钟` / `5分钟以上` |
| page | 否 | 整数 ≥1，默认 1；**大于 1 时必须同时传 `searchId`** |
| searchId | 否 | 上一页返回的分页标识，首屏不传 |

`page>1` 而没带 `searchId` 会被参数校验直接拒绝，不会自动续页。

### 海外公开作品

按来源使用 `collect_overseas` 的 `get_social_post_detail`。TikTok 传 `platform=tiktok` 和 `postId`，Instagram 传 `platform=instagram` 和 `code`，YouTube 传 `platform=youtube` 和 `videoId`，X 传 `platform=twitter` 和 `tweetId`。可从明确的标准作品路径提取标识。短链无法确认时请用户补标准链接或素材。

## 二、图片

### generate_image

```json
{"request":{"model":"doubao-seedream-5-0-pro-260628","items":[{"prompt":"..."}],"size":"1728x2304"}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| model | 是 | `doubao-seedream-5-0-pro-260628` / `gpt-image-2` / `gpt-image-2.5-sunburst-c` / `gpt-image-2.5-flare-c` |
| items | 是 | 1–9 项，每项 `prompt` 必填；`images` 传参考图 URL 数组即为图生图 |
| size | 否 | `auto`，或 `宽x高`（小写字母 x，不能用乘号） |

尺寸约束：

- seedream：`auto` / `1K` / `1.5K` / `2K`，或自定义；宽×高在 921600–4624220 之间，长边不超过短边的 16 倍。
- gpt-image 系列：`auto` 或自定义；宽和高都要能被 16 整除，长边 ≤3840，长边不超过短边 3 倍，宽×高在 655360–8294400 之间。

本 Skill 固定用：3:4 取 `1728x2304`，9:16 取 `1152x2048`，两者都满足上述约束。

同一次需求的图放进一次调用的 `items`，不要为每张图各调一次。每项独立成败，结果里各自带自己的 `prompt`、参考图和图地址。

返回结构：`{"model":"doubao-seedream-5-0-pro-260628","results":[{"prompt":"...","images":null,"image_url":"https://.../generated-images/xxx.png","error":null}]}`。**`results` 是数组，不是 `data`**；单张时也是长度为 1 的数组。`1728x2304` 可用，返回图片即为该尺寸。

中文短标题（每行 4–5 字）渲染较可靠，但这**不等于**长句也可靠，仍按"一行约 10 字"的上限写。

### prepare_image_upload

只有在说明公网链接可能被转发或下载，且已获明确外传许可后，才准备指定的脱敏图片。传 `system`（`macos`/`windows`/`linux`）+ `file_paths`（≤16 张绝对路径），获取准备参数。通过受控接口上传成功后使用对应的 `image_url`。它自己不上传、不分析。

### direct_upload_media

仅将已脱敏并获外传授权的图片、音频或视频提交给云存储，返回 `object_key` 和 `media_url`。`media_type` 必填（`image`/`audio`/`video`），来源四选一：`local_path`、`image_base64`、`media_url`、`object_key`。时间线拼接前需要它给的 `object_key`。

### recognize_image_text_direct（结果不可靠，仅作辅助）

单张图 OCR，返回文本行与整图文本。`request` 里四选一：`local_path`、`image_base64`（不带 `data:` 前缀）、`image_url`、`object_key`。

**两个已知限制，直接影响用法：**

1. **`local_path` 在本机不可用。** 传本机绝对路径会返回 `本地文件不存在：<路径>`。原因是 MCP 服务端看不到用户这台机器的文件系统。本机图片要么走 `image_base64`，要么完成隐私告知并获得同意后才可用 `prepare_image_upload` / `direct_upload_media` 换成 URL。
2. **可能对清晰的大字中文标题返回空数组 `[]`**，即使图上的文字完全正确。所以：**OCR 返回空，不能推断"图上没有文字"**。

因此核对图内文字的顺序是：先做视觉复核（把图展示出来逐字读），OCR 只作为辅助证据。不要把 OCR 的空结果写成"文字核对通过"，也不要因为 OCR 没读到就判定需要重做。

## 三、语音与音乐

### generate_speech

```json
{"request":{"text":"口播全文","voice_id":"<已确认的音色 ID>","output_format":"mp3","language":"zh"}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| text | 二选一 | 单角色文本，最长 100000 字 |
| roles | 二选一 | 多角色数组，每项 `name`+`text`，可带自己的 `voice_id` |
| voice_id | 建议填 | 必须是当前模型已授权的火山 Seed TTS 音色 ID |
| output_format | 否 | `mp3`（默认）/ `wav` / `ogg_opus` / `pcm` |
| sample_rate | 否 | 8000–48000，默认 24000 |
| emotion / speed / volume | 否 | 情绪，语速 −50~100，音量 −50~100 |
| language | 否 | 语言代码 |

**不要编造 `voice_id`。** 用户没给时，按火山官方音色列表（`https://docs.volcengine.com/docs/DoubaoVoice/Tonelist-1?lang=zh`）选一个并把依据说出来，或直接问用户。本工具只能合成，不能克隆、训练或查询音色。

### generate_music

```json
{"request":{"mode":"bgm","prompt":"温暖明亮，轻打击乐加拨弦吉他，中速，无人声","duration_seconds":30}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| mode | 否 | `bgm`（默认）/ `song` |
| prompt / lyrics | `bgm` 必填 prompt | 文本 |
| duration_seconds | 否 | 30–120（bgm）/ 30–240（song） |
| candidate_count | 否 | 1–3，>1 会创建多个独立任务 |
| resume_task_id | 否 | 超时后用它继续查同一个任务 |

服务端会自动轮询，最长约 10 分钟；超时返回 `processing` 和 `task_id`，用 `resume_task_id` 继续查，不要重新生成。**bgm 最短 30 秒**，比 15–30 秒的视频长是正常的，靠剪辑裁。

## 四、视频

### generate_video

异步提交，立即返回内部 `job_id`。

```json
{"request":{"model":"doubao-seedance-2-0-260128","prompt":"缓慢推近，热气升起，构图不变","images":["<静帧 URL>"],"duration":5,"ratio":"9:16","resolution":"720p"}}
```

| 字段 | 必填 | 取值 |
|---|---|---|
| model | 是 | `doubao-seedance-2-0-260128` / `doubao-seedance-2-5-260628` / `MiniMax-H3` / `wan3.0-video` |
| prompt | 是 | 画面与运动描述 |
| duration | 否 | Seedance 2.0：4–15；Seedance 2.5：4–30；Wan 3.0：2–30；MiniMax-H3：4–15；`-1` 为模型自主，含义随模型而定 |
| resolution | 视模型 | MiniMax-H3 必填（`768P`/`2K`）；Seedance 2.0 可 `480p`/`720p`/`1080p`/`4K`；Seedance 2.5 可 `480p`/`720p`/`1080p`；Wan 3.0 可 `480P`/`720P`/`1080P` |
| ratio | 否 | `21:9`/`16:9`/`4:3`/`1:1`/`3:4`/`9:16`，或 `adaptive`；本 Skill 统一 `9:16` |
| images | 否 | 参考图，Seedance 2.0 ≤9 张、2.5 ≤30 张、Wan ≤10 张、MiniMax-H3 ≤9 张 |
| videos | 否 | 参考视频，条数与单段时长按模型限制 |
| audios | 否 | 参考音频，条数与总时长按模型限制 |

参考素材必须是公网 HTTP(S) URL、`asset://` 素材 ID 或合规 Data URL；本地素材未获外传及链接授权时改用文字描述，不上传。

**关于口播与口型**：`audios` 是"参考音频"，用于提供音色或节奏参考，**不保证与画面口型严格同步**。所以本 Skill 不承诺"数字人口播成片"，口播默认作为独立音轨交付。

分段规则：总时长不超过模型单次上限时**一次生成完**，不要拆；超过上限才按单次最大时长分段，每段时长都要合法。只有需要连续承接时才把上一段当参考（模型支持视频参考就给 `video_url`，不支持就用上一段最后一帧当参考图）；独立新场景不需要引用。

提交返回：`{"job_id":"vg_...","status":"processing","poll_after_seconds":10,"model":"...","video_url":null,"task_id":null,"object_key":null,...}`。提交阶段 `task_id` 为 `null`，轮询后才出现。

成功返回：`{"status":"succeeded","video_url":"https://.../generated-videos/vg_xxx.mp4","task_id":"task_...","object_key":"generated-videos/vg_xxx.mp4","bytes_written":<字节数>,"provider_url":"<带签名的临时地址>"}`。

**`object_key` 是成功时直接给出的**，拼接时间线不用再为生成的视频单独上传一次。

实际返回中要注意：

- 返回文件时长可能略大于请求值（例如请求 `duration:4`，实际约 4.04 秒）。**报返回的真实时长，不要报提交时那个整数。**
- 请求 `ratio:"9:16"`、`resolution:"480p"`，可能返回 496×864（约 0.574）这类接近值，**不是严格 9:16**。所以交付里要写实际尺寸，不要写"9:16 成片"。
- 参考耗时：4 秒 480p 的任务从提交到 `succeeded` 约几分钟。轮询间隔按返回的 `poll_after_seconds`（10 秒）来，不要连续猛查。

### get_video_generation

```json
{"job_id":"<generate_video 返回的 job_id>"}
```

只查已提交的任务，不新建。处理中约每 10 秒查一次；`succeeded` 返回视频地址与结果字段，`failed` 返回真实错误信息。余额不足时错误码保留上游值，错误信息为"余额不足"。

### submit_media_timeline

把已上传到对象存储的音视频按时间线裁剪、拼接、渲染，支持多轨、文字叠加、音量与 ducking。必填 `assets`（每项 `id`+`object_key`，可带 `kind`）和 `output_key`；`clips` 里用 `asset_id` + `timeline_start`/`source_start`/`source_end` 定位，`text_clips` + `text_styles` 叠字幕，`canvas_width`/`canvas_height` 定画幅。

自动轮询最长 10 分钟，超时用 `get_media_timeline_result`（`request.task_id`）继续查。

素材从哪里来：`generate_video` 成功时已经返回 `object_key`，生成的视频可直接当时间线素材，不必再上传。图片、语音、配乐若要进时间线，用 `direct_upload_media` 换成 `object_key`（这一步未验证）。

这条链路（已有 object_key → 提交时间线 → 拿成片）**尚未端到端验证**，执行前先确认当前账号可用；不可用就交付分件加剪辑清单，并说明是拼接这一步不可用，不是素材没做出来。

## 五、通用约定

- 工具结果直接包含在 MCP 响应里，不会生成本地 JSON 文件，不要去找文件。
- 计费工具的返回里带 `consumed`，只报这个实际值；没返回就说未获知，不估算、不套用历史报价。
- 图片与语音是同步返回，视频是异步返回 `job_id` 后轮询，音乐最长轮询 10 分钟。三种节奏不同，不要用一种的假设去判断另一种。
- 国内内容调用 `collect_domestic`，海外内容调用 `collect_overseas`，以 `command` 选命令，参数写入 `request`。
- 字段缺失标记为"未返回"，不用示例数据补位。
