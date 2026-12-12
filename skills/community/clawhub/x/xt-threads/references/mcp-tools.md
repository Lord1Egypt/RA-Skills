# Threads数据助手：小题 MCP 命令

业务工具为 collect_overseas。只调用真实宿主提供的工具，不将下列子命令当作独立 MCP 工具。调用前核对当前会话提供的命令与参数定义，不自行扩展端点。

## 命令与必要输入

| 目标 | command | request 必要输入 |
| --- | --- | --- |
| 账号关键词搜索（V2） | search_threads_profiles_v2 | keyword |
| 用户名主页 | get_social_user_profile | platform=threads；username |
| 帖子链接详情 | get_threads_post_detail_v3 | url |
| 账号关键词搜索 | search_threads_profiles | keyword |
| 热门帖／最新帖 | search_threads_top／search_threads_recent | keyword |
| 按 ID 帖子详情 | get_threads_post_detail | postId |
| 通用帖子详情 | get_social_post_detail | platform=threads；postId |
| 按 ID 账号资料 | get_threads_user_profile_by_id | userId |
| 账号帖子列表 | get_social_user_posts | platform=threads；userId |
| 账号回复／转发列表 | get_threads_user_replies／get_threads_user_reposts | userId |
| 帖子评论 | get_social_post_comments | platform=threads；postId |

参数值“真实…”应替换为用户提供或接口返回的对应值，不能照抄占位符。表中列出必要输入；其他参数和枚举以当前工具定义为准，不猜测字段。业务 success=false、code≠200 或关键字段全空时报告该分支未完成，不能仅因工具存在称成功。

## 优先路由与标识

- 搜账号优先 search_threads_profiles_v2，request={keyword:"用户关键词"}。按任务选择账号搜索入口，不为同一结果重复调用两个版本。
- 查已知用户名用 get_social_user_profile，request={platform:"threads",username:"真实用户名"}。username 不带 @，从真实输入或搜索 node.username 取得。
- 查帖子完整链接优先 get_threads_post_detail_v3，request={url:"用户真实帖子完整链接"}。它使用 url；get_threads_post_detail 使用 postId，不能互换。
- userId 来自搜索 node.id／node.pk 或成功主页 data.user.id；postId 数字 ID 与短码 code 不同，全部保留字符串。不要把 /post/ 后的短码直接当数字 postId，不自行计算或猜测。
- 表格列出各入口的必要参数。直达 Threads 子命令不加 platform；通用 get_social_* 才需要 platform=threads。其余筛选或分页字段未确认时先核对实时定义，不从其他平台复制 timeout、cursor、max_id 等键。

## 返回结构

账号搜索 V2：data.results[].node，常见 username、id、pk、full_name、follower_count、text_post_app_is_private。
用户名主页：data.user，含 biography、follower_count、is_verified、username、id 等；粉丝数不是粉丝名单。
V3 详情：data.post，含 id、code、url、username、text、taken_at、like_count、reply_count、repost_count、quote_count、view_count。taken_at 是时间戳，按实际单位换算；view_count=null 时标未返回。reply_count／repost_count 是计数，不等于实际评论、回复、转发条目。

## 按输入选择入口

已有用户名时直接查询公开主页；需要发现账号时使用账号搜索，从结果中取得 username 和 userId。
已有完整帖子链接时使用 get_threads_post_detail_v3；只有真实 postId 时使用对应的 ID 详情入口。接口未返回必要数据且用户同时提供真实完整链接时，可切换链接详情入口一次；不能将数字 ID 拼成假链接。
需要账号作品、回复或转发列表时，分别选择对应的 userId 入口；需要某条帖子的评论时，使用帖子评论入口。
用户回复列表不是某条帖子的评论列表；user_reposts 是读取账号转发记录，不是替用户转发。通用 get_social_comment_replies 的 platform 枚举不包含 threads，不调用它来凑楼中楼功能。
响应出现 paginationContext 不等于当前命令支持对应的请求分页协议。默认一个结果页；未确认续查字段时说明范围，不承诺全量。

## 范围

不提供粉丝／关注名单、私有资料、发帖、转发操作、点赞、私信或后台广告数据。只有接口返回有效数据后才能称完成，不把“工具名称存在”写成“已拿到内容”。
