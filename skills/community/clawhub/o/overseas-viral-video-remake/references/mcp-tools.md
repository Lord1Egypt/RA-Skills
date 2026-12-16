# 小题海外公开数据

先读取当前会话的小题工具声明。实际调用 `mcp__ai_tool_center__collect_overseas`，传顶层 `command` 与 `request`。部分客户端的前缀不同，按当前工具显示名称识别。表中命令是参数值。

| 平台 | 搜索作品 | 作品详情 | 评论 |
| --- | --- | --- | --- |
| TikTok | `search_social_posts`，`platform:"tiktok"`、`keyword`。空列表可用 `search_tiktok_posts` 重新查 | `get_social_post_detail`，`platform:"tiktok"`、`postId` | `get_social_post_comments`，`platform:"tiktok"`、`awemeId` |
| Instagram | `search_instagram_reels` 或 `search_instagram_general`，均传 `keyword` | `get_social_post_detail`，`platform:"instagram"`、`code` | `get_social_post_comments`，`platform:"instagram"`、`code` |
| YouTube | `search_social_posts`，`platform:"youtube"`、`keyword`，可用 `uploadDate:"thisWeek"` | `get_social_post_detail`，`platform:"youtube"`、`videoId` | `get_social_post_comments`，`platform:"youtube"`、`videoId` |
| X | `search_social_posts`，`platform:"twitter"`、`keyword`，可用 `searchType:"LATEST"` | `get_social_post_detail`，`platform:"twitter"`、`tweetId` | 仅在任务需要并有当前可用能力时读取 |

账号和作品 ID 优先读取原始字符串，避免超长整数精度损失。游标按原值和原类型传回。

搜索响应常见路径以实际数据为准。TikTok `data.data[].aweme_info`，Instagram `data.data.items[]`，YouTube `data.videos[]` 与 `data.shorts[]`，X `data.timeline[]`。详情或评论嵌套层与搜索可不同。`success:true`、`code:200` 后还需核对实际对象和记录，空列表单列。

首次请求不传游标。下一页保留同一平台、关键词或对象与查询条件，回传当次 `paginationContext` 及真实下一页字段。TikTok 搜索 `cursor → offset`，TikTok 评论 `cursor → cursor`，Instagram 搜索 `pagination_token → paginationToken`，YouTube 搜索 `continuation_token → nextToken`、评论 `continuation_token → cursor`，X 搜索 `next_cursor → cursor`。未返回续页或重复游标即停止。Instagram 评论需要下一页时沿用接口实际返回的 `minId`。当前定义与示例有差异时以实际工具声明和返回为准。

用平台原帖、官方主页或已核实的 permalink 对外引用。可见数字保留口径和采集时间。缺失不补零。鉴权失败转 [配置引导](auth-prompt.md)，单平台错误保留其他平台结果。超时只对有恢复依据的失败项再试一次。

## TikTok 搜索参数和空列表

| 参数 | 写法 |
| --- | --- |
| `sortType` | 字符串 `RELEVANCE` 或 `MOST_LIKED`，不传数字 |
| `publishTime` | `ALL`、`ONE_DAY`、`ONE_WEEK`、`ONE_MONTH`、`THREE_MONTHS`、`HALF_YEAR` |
| `region` | 可选市场代码字符串，传两位大写国家代码，如 `US`、`GB`。按来源实际支持的市场使用 |

```json
{"command":"search_social_posts","request":{"platform":"tiktok","keyword":"portable espresso maker","sortType":"RELEVANCE","publishTime":"ONE_MONTH","region":"US"}}
```

联用时间与地区条件时，可能返回 `code:200` 且 `data.data:[]`。空列表按以下顺序处理：

1. 改用同一关键词的 `search_tiktok_posts`，只传 `keyword`，从新搜索开始。旧搜索的游标和 `paginationContext` 留在原查询。
2. 有结果时按作品发布时间重新筛时间，并检查目标市场证据。仍为空时可换一个明确的同义词或产品名。用户要求的时间和地区不因放宽请求参数而改变。
3. `region:"US"` 是搜索线索，可能混入其他地区作品。核对作者公开自述、主页或持续本地内容。单条作品的 `region` 和作者所在地分开记录，无法确认时标记「市场待核验」。

## TikTok 字段速查

以下路径从实际返回的业务对象取值。搜索取 `data.data[].aweme_info`，详情取 `data.aweme_detail`。

| 内容 | 在作品对象内取值 |
| --- | --- |
| 作品 ID | `aweme_id` |
| 作者 | `author.unique_id`、`author.nickname`，需要查主页时取 `author.sec_uid` |
| 配文和发布时间 | `desc`、`create_time`（Unix 秒，按市场时区转换） |
| 视频时长 | 优先 `video.duration`，毫秒。若回包还有顶层时长，按字段单位核对后再换算 |
| 播放、赞、评、分享、收藏 | `statistics.play_count`、`statistics.digg_count`、`statistics.comment_count`、`statistics.share_count`、`statistics.collect_count` |
| 作品地区 | `region`，单独标注作品地区 |
| 视频媒体地址 | 详情中的 `video.play_addr.url_list`。按实有字段考虑 `video.play_addr_h264.url_list`，按地址去重 |

评论用 `get_social_post_comments` 和 `{"platform":"tiktok","awemeId":"<作品 ID>"}`。读取 `data.comments[]`，优先取 `cid`、`text`、`digg_count`。本次实际样本内按可见赞数筛选，赞数缺失时不标「高赞」。

## 作品链接与视频拆解

先从已确认的作品链接提取 TikTok `/video/…`、Instagram `/reel/…` 或 `/p/…`、YouTube `watch?v=…` / `youtu.be/…` / `/shorts/…`、X `/status/…`。可按宿主能力解析官方分享短链，核对最终平台和对象。直接读作品详情。Instagram Reels 搜索无结果时，改用通用搜索并筛 `is_video`、`media_type` 或媒体记录。X 搜索筛含视频媒体的帖子。

YouTube 结果偏离产品时，将查询收窄为产品名或型号加 `review`、`demo` 等用途词。可传 `duration:"short"` 降噪。合法值为 `all`、`short`、`medium`、`long`。短时长筛选仍会返回普通视频，按实际时长、作品格式和产品契合度复核 Shorts 或短视频候选。

YouTube 字幕使用 `get_youtube_video_captions`。只传 `videoId` 得到的是语言列表。要读文字再传实际语言的 `languageCode` 和 `format:"srt"`，从返回的 `data.content` 读时间码和字幕。没有语言轨、字幕为空或只能读标题时，分别记录。YouTube 详情的 `video_url` 可能是观看页，只有真实视频媒体地址或用户提供的视频才能送视频理解。

## 视频直链与 COS 兜底

用 `analyze_video_with_prompt`，顶层传 `video_url` 和 [标准分析提示词](video-analysis-prompt.md)。按作品执行以下顺序，取得实际分析后停止：

1. **主直链。** 从作品详情取实际可访问的 HTTP(S) 视频地址。TikTok 优先 `video.play_addr.url_list`，Instagram 用实际视频地址或视频变体，X 选 MP4 变体。网页观看链接只作来源链接。按工具约束核对 50 MB 上限。
2. **备用直链。** 主地址在模型侧拉取或理解失败时，换同一作品 `url_list` 中一个不同的有效地址，优先 MP4/H.264。HTTP 200/206 或 `Content-Type: video/mp4` 只能说明本次客户端访问的响应，模型能否读取以实际分析为准。不要反复用两个分析工具重试同一地址。
3. **本地下载后上传小题 COS。** 主备地址仍无法被模型读取，或用户已提供本地视频时，使用宿主的下载或附件能力获得完整视频文件。按公开访问和用户授权范围处理素材。校验本地文件可读、非 HTML 错误页且视频完整。对 206 响应确认已取得完整文件，仅有首个分段时不能上传当成全片。
   - 调用 `prepare_media_upload`，传 `{"request":{"file_paths":["<本地视频绝对路径>"],"system":"macos"}}`。按实际宿主使用 `macos`、`linux` 或 `windows`。
   - 核对返回的 `media[]` 中 `file_path` 与当前文件一致，仅将该文件通过受控接口上传至核实过的小题 COS，确认上传成功。临时地址仅用于本次任务。
   - 取相同 `media[]` 项的 `media_url` 再调用 `analyze_video_with_prompt`。只有 `object_key` 时可用 `get_media_metadata` 核对对象及实际 `media_url`，不要把对象键或本地路径当作视频 URL。
4. **只做有证据的结构拆解。** 当前宿主无法下载或上传、源媒体不可访问或 COS 仍无法分析时，保留已获得的字幕、配文、评论或元数据。只按证据描述文字结构，标记「画面待验证」。需要完整镜头拆解时，请用户提供可读取的视频。

**大文件。** 大小未知且无法本地确认，或已超过 50 MB 时，按当前工具说明调用 `submit_video_target_size_compression`，`request.max_output_size_mb:47`。直链模型侧拉取失败时，可先经上述上传路径取得实际 COS `object_key`，使用压缩工具的 `cos_object_key` 字段。按真实 `job_id` 查询 `get_video_target_size_compression`，只使用 `succeeded` 返回的 `download_url`。明确鉴权失败时回到鉴权引导，额度不足时停止付费处理并交付已取得证据。
