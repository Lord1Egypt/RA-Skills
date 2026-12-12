# YouTube 命令

调用小题 collect_overseas。搜索、详情与评论／回复通用命令必须填 platform=youtube；频道与字幕独立命令不增加未声明的 platform 字段。

## 命令表
| 子命令 | 必要输入 | 可选字段 |
| --- | --- | --- |
| search_social_posts | platform=youtube、keyword | nextToken、uploadDate、duration、sortBy、timeout、paginationContext |
| get_social_post_detail | platform=youtube、videoId | lang、timeout、paginationContext |
| get_social_post_comments | platform=youtube、videoId | cursor、languageCode、countryCode、sortBy、timeout、paginationContext |
| get_social_comment_replies | platform=youtube、cursor | languageCode、countryCode、timeout、paginationContext |
| get_youtube_channel_videos | channelId | cursor、timeout、paginationContext |
| get_youtube_channel_shorts | channelId | continuationToken、timeout、paginationContext |
| get_youtube_video_captions | videoId | languageCode、format、timeout、paginationContext |

## 搜索
```json
{"command":"search_social_posts","request":{"platform":"youtube","keyword":"Singapore travel guide"}}
```
| 筛选字段 | 实际枚举 |
| --- | --- |
| uploadDate | all、lastHour、today、thisWeek、thisMonth、thisYear |
| duration | all、short、medium、long |
| sortBy | relevance、uploadDate、viewCount、rating |

字段与大小写严格一致。duration 的分类边界以当时服务说明为准，不凭名称猜具体分钟数。缺少要求时省略筛选。

搜索常见 data.videos、shorts、channels、playlists、continuation_token。按用户目标区分视频、频道与播放列表，不把其他卡片混作作品数。视频常见 video_id、channel_id、title、author、url、description_snippet、duration、published_time、view_count、thumbnails。description_snippet 是摘要，不是完整正文或字幕。相对时间和展示型计数保留原文，不编成精确发布日期／播放数。

续查将真实 continuation_token 传入 nextToken，保持相同关键词与筛选。没有 token 或没有新增内容则停止。

## 视频详情
```json
{"command":"get_social_post_detail","request":{"platform":"youtube","videoId":"真实video_id"}}
```
videoId 取真实搜索结果、用户明确提供的 ID，或从标准 watch?v=、youtu.be/、/shorts/ 链接明确解析的作品标识；不能把频道 handle、playlist ID 当 videoId。无法可靠展开的短链不猜标识。

详情按实际结构提取标题、简介、频道、时长、发布时间、观看／点赞／评论等公开指标；缺字段明确说明，不保证全部指标。lang 是该命令的可选语言字段，不能机械改成字幕接口的 languageCode。文字元信息不足以证明实际视听内容。

## 评论与回复
```json
{"command":"get_social_post_comments","request":{"platform":"youtube","videoId":"真实视频ID"}}
```
一级评论支持可选 cursor、languageCode、countryCode、sortBy；sortBy 枚举按实时 Schema 核对，未要求时省略，不能套用搜索排序枚举。按真实响应取得评论集合与用于下一页的 cursor／continuation。

YouTube 楼中楼与另外两个平台不同：回复命令只接受真实回复 cursor，不用 videoId＋commentId。
```json
{"command":"get_social_comment_replies","request":{"platform":"youtube","cursor":"父评论条目实际返回的回复游标"}}
```
父评论条目中的 reply_continuation_token 应原样映射为 cursor。一级评论列表顶层 continuation_token 是下一页一级评论，不能用于回复。其他结构下优先寻找明确属于该父评论 replies 的 continuation／cursor；不能把一级评论的下一页 token、评论 ID、视频 ID 或任意字符串当回复 cursor。条目只有回复数量而无回复游标时说明无法继续该分支，不拼造 token。 回复查询成功时，结果在 data.comments[]，可含 comment_id、content、author、published_time、like_count、reply_level 等；通过 reply_level 等实际返回字段和父子关联区分评论与回复层级。只有获得实际回复条目才说明已取到回复，空结果仍按空结果处理。回复页若有续查 cursor，继续原样回传；分别去重一级评论与回复，不把已返回数量宣称为全部评论。

## 频道 Videos 与 Shorts
```json
{"command":"get_youtube_channel_videos","request":{"channelId":"真实频道ID"}}
```
```json
{"command":"get_youtube_channel_shorts","request":{"channelId":"真实频道ID"}}
```
channelId 来自用户明确提供或真实 channel_id，不用展示名称、@handle 或视频 ID 代替。频道 videos 与 shorts 的结果分别整理，不能混为全部频道内容。

常见 data.channel、videos／shorts、continuation_token；按实际结构取视频列表。videos 续查将真实 continuation_token 映射到 cursor；shorts 则映射到 continuationToken，两个请求键不能统一。无 token 不自动遍历其他标签或推测完整频道历史。频道信息中出现订阅数只代表公开计数，不等于订阅者名单。

## 字幕
```json
{"command":"get_youtube_video_captions","request":{"videoId":"真实视频ID","format":"txt"}}
```
format 实际枚举为 srt、xml、json3、txt，不含 vtt。未传 languageCode 时，服务可能只返回可用语言目录：例如 data.captions=[{language_code:"en",language_name:"English"}]；即使 format=txt，也不能把该目录当作字幕正文。需正文时先从真实目录选择用户指定语言；用户未指定则按目标选择已有语言并注明，再带 languageCode 发起字幕请求。语言选择不等同自动翻译，没有该语言时不伪造代码。

字幕正文分支只有实际请求成功并返回内容才能算完成；额度不足或服务失败时停止，不能用语言列表补造文本。 字幕正文可位于 data.content，并伴随 format、language_code、language_name、video_id 等元信息；应分析实际 content，不把 language_name 当正文。按实际 data.captions 等结构处理：只有真正返回文字／字幕段时才做文本分析；返回地址时只有成功读取实际内容后才说已取得字幕。保留返回语言、时间码和机器生成信息（若有），不要根据请求格式声称实际结果具有时间轴。关闭、缺失或取不到字幕时如实说明，不编造口播稿；其他语音转写／翻译需另有可用工具与对应任务授权。

## 边界
不提供上传、评论发布、私信、点赞、频道后台、收益与广告投放、订阅者名单、直播实时弹幕或全量历史监测。搜索或字幕不是视频镜头分析；要拆解视听节奏，需实际观看／转写等额外能力。
