# Threads数据助手任务链路

按用户目标和已有输入选择对应入口，仅补取任务必要字段，不机械遍历所有命令。

## 搜账号 → 查主页

1. search_threads_profiles_v2，request={keyword:"用户关键词"}。
2. 逐条读取 data.results[].node，仅在确需简介等补充字段时，用 node.username 调用 get_social_user_profile，request={platform:"threads",username:"真实用户名"}。
3. 保留 username、id、full_name、follower_count 和真实公开状态。private=true 不尝试进入私有内容。

## 帖子链接 → 内容与互动分析

用户提供真实 Threads 完整帖子 URL 时直接 get_threads_post_detail_v3，request={url:"用户帖子链接"}，读取 data.post.text 和互动计数。不要把 reply_count 写成已采集评论。
只有 postId 而无完整链接时，可用对应 ID 入口；若解析失败，说明需要用户提供真实帖子链接以使用 V3，不生成 /@unknown/post/ 之类 URL。

## 关键词找热门／最新帖或采集回复

热门帖子用 search_threads_top，最新帖子用 search_threads_recent，关键词填 keyword。账号回复与转发列表分别用 get_threads_user_replies、get_threads_user_reposts，传真实 userId；帖子评论用 get_social_post_comments，传 platform=threads 与真实 postId。只调用任务需要的入口；出现错误时保留已取得的数据并报告缺项，不循环切换无关命令，不用主页资料冒充搜索或评论结果。
