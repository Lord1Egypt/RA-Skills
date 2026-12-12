# Facebook数据助手：小题 MCP 命令

业务工具为 collect_overseas。只调用真实宿主提供的工具，不将下列子命令当作独立 MCP 工具。调用前核对当前会话提供的命令与参数定义，不自行扩展端点。

## 命令与必要输入

| 目标 | command | request 必要输入 |
| --- | --- | --- |
| 主页链接解析 ID | get_facebook_user_id | url |
| 关键词搜公开帖 | search_social_posts | platform=facebook；keyword |
| 账号公开帖子 | get_social_user_posts | platform=facebook；profileId |
| 帖子评论 | get_social_post_comments | platform=facebook；postId |
| 评论楼中楼 | get_social_comment_replies | platform=facebook；postId、commentId、expansionToken |

参数值“真实…”应替换为用户提供或接口返回的对应值，不能照抄占位符。表中列出必要输入；其他参数和枚举以当前工具定义为准，不猜测字段。业务 success=false、code≠200 或关键字段全空时报告该分支未完成，不能仅因工具存在称成功。

## 参数与标识接力

- get_facebook_user_id 只用 url；读取返回 data.profile_id，下一步以 profileId 字符串传给 get_social_user_posts。profile_id 与 profileId 是响应／请求的不同命名，不能混用。
- 搜帖用 search_social_posts，request={platform:"facebook",keyword:"用户关键词"}。主页帖子用 get_social_user_posts，request={platform:"facebook",profileId:"真实主页ID"}。
- 评论用 get_social_post_comments，request={platform:"facebook",postId:"真实帖子标识"}。搜索／主页结果可同时含 post_id、comments_id、url；保留三者，不把 author.id、shares_id、reel 视频 ID 当作评论帖子标识。
- comments_id 非空时优先将其用于评论查询；只有 post_id 时按当前命令定义传入。评论数量、访问范围与实际返回条目可能不同，空结果不证明帖子没有评论。
- 楼中楼精确请求键为 postId、commentId、expansionToken（另带 platform=facebook）。父评论响应字段为 comment_id、expansion_token；不要把 legacy_comment_id、reply_id 或外层 cursor 替代它们。token 必须取自同一原帖、同一父评论的真实响应，不能手工生成。

## 返回结构

搜索／主页帖：data.results[]，常见 post_id、url、message／message_rich、author、comments_id、comments_count、reactions_count、reactions、reshare_count、image、video_files、timestamp。message=null 的共享帖子可能有 attached_post.message，明确标为附带转发内容，不填成作者原文。
一级评论：data.results[]，常见 comment_id、message、author、created_time、depth、replies_count、expansion_token。replies_count=0 时通常不额外查回复；只有实际返回回复条目后才能说明已获得楼中楼。
计数只解释实际字段，不能把 reactions_count 全部称为点赞；其中 like 分项有值时才单列点赞。媒体 URL 可能过期，不自动下载全部媒体。

## 分页与范围

响应 cursor、paginationContext 原样保留。继续翻页前核对当前命令接受的分页键，不因响应出现 cursor 就添加未声明字段或自动遍历。
通用 get_social_post_detail 与 get_social_user_profile 的平台枚举均不含 facebook，因此不使用它们补独立详情或个人主页资料。帖子正文优先取搜索／主页结果，主页 ID 解析不是完整个人资料查询。
不提供好友／粉丝名单、私有群组或帖子、独立直播与商城商品、私信发布、广告投放或自动监控。
