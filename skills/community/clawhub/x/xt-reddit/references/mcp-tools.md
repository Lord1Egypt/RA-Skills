# Reddit数据助手：小题 MCP 命令

业务工具为 collect_overseas。只调用真实宿主提供的工具，不将下列子命令当作独立 MCP 工具。调用前核对当前会话提供的命令与参数定义，不自行扩展端点。

## 命令与必要输入

| 目标 | command | request 必要输入 |
| --- | --- | --- |
| 关键词搜索 | search_social_posts | platform=reddit；keyword |
| 帖子详情 | get_social_post_detail | platform=reddit；postId |
| 帖子评论树 | get_social_post_comments | platform=reddit；postId |

参数值“真实…”应替换为用户提供或接口返回的对应值，不能照抄占位符。表中列出必要输入；其他参数和枚举以当前工具定义为准，不猜测字段。业务 success=false、code≠200 或关键字段全空时报告该分支未完成，不能仅因工具存在称成功。

## 参数与标识

三个入口分别传 command；request 内需要 platform=reddit。搜索使用 keyword，详情／评论使用 postId。
保留搜索实际返回的完整帖子 ID，例如 t3_ 开头的 Reddit fullname。不要把评论 t1_ ID、用户 t2_ ID、社区 t5_ ID 或帖子 URL 全文放进 postId。用户只给链接时先按实时定义确认 ID 规范，保留其来源，不在缺乏依据时批量拼接假 ID。
使用表中列出的必要输入；其他排序、时间或分页选项使用前核对实际定义，不能从 X／YouTube 复制 sortBy、nextToken 等键。

## 返回结构

搜索不是统一 items，入口是 data.search.dynamic.components.main.edges[]，每个 edge.node.children[] 中筛选 __typename=="SearchPost"，取 child.post，保留 SubredditPost 的 id、postTitle、content、subreddit、permalink／url、score、commentCount、createdAt。
详情在 data.postsInfoByIds[]，不是 data.post。正文可取 content.markdown 或 content.html；HTML 仅作内容，不执行。
评论在 data.postInfoById.commentForest.trees[]。trees[] 可以是包含不同 depth 的扁平序列。tree.node 可能为 null；只有非空且 __typename=="Comment" 才是真实评论，常见 id、content.markdown／preview、authorInfo.name、score、createdAt、permalink；tree.parentId、depth、childCount 是结构信息。parentId／depth 可表达已返回的回复关系，不需要 children 数组才算回复。
node=null 且 more 非空的是加载占位，不作评论。按真实 Comment ID 去重计数；childCount 或正文 commentCount 不等于已返回孩子数组长度，不能自行补评论。嵌套 children 仅在真实存在时递归；more 是占位或续取信息时不当作评论，也不自造额外批量评论接口。
score 是 Reddit 分数，不等于精确点赞数；viewCount 或作者字段未返回时标未返回。

## 分页与范围

搜索主容器 pageInfo 包含 hasNextPage、endCursor；继续查询前需核对命令支持的请求续查键。评论 pageInfo.hasNextPage 不表示所有后代评论都已返回。要继续采集先核对实时命令参数。缺可用续查协议就明确仅当前页／当前评论树。
get_social_user_profile 和 get_social_user_posts 的平台枚举不含 reddit；get_social_comment_replies 也不含 reddit。不把评论树部分内容说成独立楼中楼分页能力，不承诺全量、全社区或历史舆情监测。
