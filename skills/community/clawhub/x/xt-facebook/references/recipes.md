# Facebook数据助手任务链路

按用户目标和已有输入选择对应入口，仅补取任务必要字段，不机械遍历所有命令。

## 主页 → 帖子 → 评论

1. get_facebook_user_id，request={url:"用户真实主页链接"}；读取 data.profile_id。
2. get_social_user_posts，request={platform:"facebook",profileId:"实际profile_id"}；解析 data.results[]。
3. 对用户目标帖子取真实非空 comments_id，作为 get_social_post_comments 的 postId；没有时使用实际 post_id，并保留可能空返回的限制。
4. 评论真实成功后才分析需求主题；不要把 comments_count 当成已收集数量。

## 关键词搜帖

search_social_posts，request={platform:"facebook",keyword:"用户关键词"}。直接整理 results 中已有正文和互动，无需再调用不支持 Facebook 的详情接口。搜索可能包含群组公开帖、Reels 与共享内容，保留原始 type、url 和来源。

## 条件楼中楼

仅对用户需要且父评论有真实 comment_id、expansion_token 的目标查询。取自同一响应的 postId、commentId、expansionToken，调用 get_social_comment_replies。当前返回解析失败时停止该分支；不拼 token、不把 reply_id 当 expansionToken，也不把当前一级评论当作楼中楼成功结果。
