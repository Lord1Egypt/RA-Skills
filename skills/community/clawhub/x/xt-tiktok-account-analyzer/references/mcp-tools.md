# TikTok 账号与作品命令

使用小题 `ai-tool-center` 的 **`collect_overseas`**，命令放入 command、参数放入 request。通用社媒命令必须传 `platform: "tiktok"`。不要使用 collect_domestic 或把工具名猜为 HTTP 路径。

## 已核验参数

| 子命令 | 定位输入 | 允许的其他字段 | 实际返回 |
| --- | --- | --- | --- |
| get_social_user_profile | platform=tiktok，uniqueId 或 secUid | timeout、paginationContext | data.user 与内层状态 |
| get_social_user_posts | platform=tiktok、secUid | cursor、sort、timeout、paginationContext | data.items、data.paginationContext |
| get_tiktok_post_detail | postId | timeout、paginationContext | data 中的一条作品对象 |

三者均已实际调用成功。已验证资料请求：

```json
{"command":"get_social_user_profile","request":{"platform":"tiktok","uniqueId":"tomcurtainofficial"}}
```

以资料实际返回的 `user.sec_uid` 继续：

```text
command = get_social_user_posts
request = {"platform":"tiktok", "secUid": 实际 user.sec_uid}

command = get_tiktok_post_detail
request = {"postId": 实际 items 中的 workId}
```

首查省略 cursor、sort 和 paginationContext，不固定传 0 或空字符串。sort 枚举未核验，不试传 latest、hot 或 createTime；需要排序时可对已获取样本本地整理并说明。当前命令没有 count、pageSize、地区或日期请求字段，不能复制其他平台参数。

还有通用详情 `get_social_post_detail(platform=tiktok, postId=...)` 的工具定义，但本包选择已实测的 get_tiktok_post_detail，不为同一作品重复调用两种入口。

## 账号标识

@handle 输入去除前导 @ 后作为 uniqueId；完整 TikTok 主页路径中的 @handle 可按实际链接解析。secUid 使用用户提供或资料返回的完整 sec 标识，不拿数字 uid、作品 ID、昵称或短链码替代。

没有独立昵称账号搜索或喜欢作品列表命令。不用作品关键词搜索冒充准确账号定位；只有昵称时请补充 handle／主页链接。短链不能可靠解析时请补完整主页链接，不猜账号。

## 资料 data.user

实际返回字段包括：

| 字段 | 含义 |
| --- | --- |
| nickname、unique_id | 昵称与 handle |
| uid、sec_uid | 分别保留账号 UID 与 sec 标识 |
| follower_count、following_count | 粉丝数、关注数 |
| total_favorited | 账号获得的赞，不是该账号喜欢作品的列表或数量证明 |
| aweme_count、visible_videos_count | 资料报告的作品规模，不是本次取得数量 |
| signature | 简介 |
| avatar_thumb.url_list 等 | 头像地址，按需要使用 |
| share_info.share_url | 实际返回的主页分享链接，不自行拼造 |
| custom_verify、enterprise_verify_reason、verification_type | 仅按明确含义展示，不猜未确认枚举 |

位置、标签、性别等字段只在实际返回且任务需要时使用，不借外部简介推断完整粉丝画像。show_favorite_list、has_open_favorite 等可见性字段不能当作已获取喜欢列表，也不能仅凭没有命令断言用户把列表设为私密。

## 主页作品 data.items

本次返回 23 条，账号资料报告 260 条，不能视为全量；且接口原顺序不是发布时间倒序。

| 字段 | 处理 |
| --- | --- |
| workId | 作品标识，按字符串保留，详情传 postId |
| content | 实际文案，可截取作显示文字，不能伪装成独立原标题 |
| shareLink | 作品实际链接 |
| publishTime | 实测为 Unix 秒级时间；按实际格式确认后转换 |
| mediaType、workType | 保留实际值；没有枚举定义不扩展解释 |
| authorData | 作者信息，可能缺粉丝、获赞、作品规模等资料字段 |
| statsData.viewCount | 播放 |
| statsData.likeCount | 点赞 |
| statsData.commentTotal | 评论 |
| statsData.favoriteCount | 收藏，不是作者喜欢了该作品 |
| statsData.shareTotal | 分享 |
| videoData、musicData | 媒体和音乐元数据；地址返回不等于已观看／试听 |

forwardTotal、repostTotal、whatsappShareTotal 不随意与 shareTotal 加总，以免重叠计数。作者信息与独立资料可能来自不同时间或来源，缺项不自动覆盖，统计差异要说明。

详情返回与列表相似的单个作品结构，直接读取 data.workId、data.content、data.statsData 等，不强套 data.items 或抖音 aweme_detail。只在任务缺字段或需核对时补详情，保持同一作品 ID。

## 分页上下文与边界

实际列表只返回 items 和 paginationContext，没有独立 cursor、nextCursor、has_more 或已确认的下一页位置。paginationContext 是不透明续查／来源上下文，不能当页码或下一页游标；不要解码、拆分、展示或复制到其他账号。

原版“一次返回全部作品”的说明不能作为新 MCP 全量证明。本包未实测成功分页，不自动发送 cursor=0 或重复首查。用户查看更多时先展示本次缓存剩余记录；需要超出本次范围时，只有宿主明确提供真实续查协议和下一页位置后才继续，否则说明当前不能可靠续查。

## 状态

外层检查 MCP isError、code=200、success=true；资料存在 status_code 时也核对。本次资料为原始结构，列表和详情为另一套字段，不强行套统一数据模型。实际若有 partial、缺字段、缓存、来源降级或完成状态则保留，不假定每个响应都提供这些字段。
