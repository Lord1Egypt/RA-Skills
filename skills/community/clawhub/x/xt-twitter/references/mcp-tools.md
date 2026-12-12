# X数据助手：小题 MCP 命令

业务工具为 collect_overseas。只调用真实宿主提供的工具，不将下列子命令当作独立 MCP 工具。调用前核对当前会话提供的命令与参数定义，不自行扩展端点。

## 命令与必要输入

| 目标 | command | request 必要输入 |
| --- | --- | --- |
| 帖子详情 | get_social_post_detail | platform=twitter；tweetId |
| 帖子评论会话 | get_social_post_comments | platform=twitter；tweetId |
| 账号公开帖子 | get_social_user_posts | platform=twitter；restId |
| 关键词搜索 | search_social_posts | platform=twitter；keyword |
| 独立账号资料 | get_social_user_profile | platform=twitter；restId |

参数值“真实…”应替换为用户提供或接口返回的对应值，不能照抄占位符。表中列出必要输入；其他参数和枚举以当前工具定义为准，不猜测字段。业务 success=false、code≠200 或关键字段全空时报告该分支未完成，不能仅因工具存在称成功。

## 标识与参数

- 对外平台称 X／Twitter／推特，请求值始终是 twitter，不是 x。tweetId、restId 必须用字符串。tweetId 可从用户提供的真实 x.com／twitter.com 帖子 URL 的 /status/ 后读取。
- restId 是数字用户标识，不是 @用户名。优先从已成功的详情 data.author.rest_id 或时间线作者信息取得；不把 screen_name 改写成 restId。
- 搜索允许 keyword、searchType、cursor、timeout、paginationContext；searchType 未明确枚举时省略。详情允许 tweetId、timeout、paginationContext；评论允许 tweetId、cursor、timeout、paginationContext；主页帖子允许 restId、cursor、timeout、paginationContext；独立资料允许 restId、timeout、paginationContext。每项都另带 platform=twitter；不要传未声明的近义键。

## 返回结构

详情正文常见 data.text／display_text；公开指标有 likes、retweets、replies、quotes、bookmarks、views。保留字符串 views 与原始日期格式，不把缺失值补 0。作者常见 data.author.rest_id、screen_name、name。
评论接口的 data 本身仍是原帖对象；评论会话在 data.thread[]，原帖 replies 是数量，不能当作评论数组。thread 内条目可能包含多层会话或提及关系，优先保留 conversation_id、in_reply_to 等真实关联，不一律判为一级评论，不宣称拿齐全部回复。
主页帖子在 data.timeline[]，条目 ID 常见 tweet_id；详情或会话条目常见 id。主页续查用响应 next_cursor 回传请求 cursor；prev_cursor 不代替下一页。评论返回 cursor；仅按同一帖子继续。
data.user 或帖子作者附带信息可用于当前任务，但不能包装成独立资料接口已成功。

## 范围

不提供粉丝／关注名单、独立二级回复分页命令、私密账号、发布、转推、点赞、私信、广告后台或持续监控。搜索样本不是全站热榜。独立账号资料或关键词搜索查询失败时保留已取得详情／时间线，不改用昵称试数字 ID。
