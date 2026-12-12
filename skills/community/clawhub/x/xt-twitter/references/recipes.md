# X数据助手任务链路

按用户目标和已有输入选择对应入口，仅补取任务必要字段，不机械遍历所有命令。

## 已知帖子：详情 → 评论 → 作者作品

1. 从用户真实帖子 URL 读取 tweetId，调用 get_social_post_detail，request={platform:"twitter",tweetId:"真实帖子ID"}。
2. 仅需要评论时再调用 get_social_post_comments，沿 data.thread[] 提取真实评论会话。
3. 需要作者对标时，从详情 data.author.rest_id 取得真实 restId，调用 get_social_user_posts。已有作者信息够用时不重复查询独立资料入口。
4. 保留原文、ID、查询时间和实际互动数据；以真实 text 分析观点，不由媒体 URL 推断未观看的视频内容。

## 关键词调研

search_social_posts 的 keyword 用用户关键词，platform=twitter。若查询返回解析失败，报告该分支未完成，不重新鉴权、不换关键词或反复重试。用户同时给了明确帖子或 restId 时可完成独立的已知目标查询。

## 评论表格整理

只整理 thread[] 内真正存在的条目，按 id 去重。列可用“原帖ID、会话帖子ID、正文、作者、点赞、回复数、原始时间、关联标识”；无来源链接就标未返回，不自行伪造服务返回。
