# Reddit数据助手任务链路

按用户目标和已有输入选择对应入口，仅补取任务必要字段，不机械遍历所有命令。

## 搜索结果结构提取

```text
seen = set()
for edge in response.data.search.dynamic.components.main.edges or []:
    for child in edge.node.children or []:
        if child.__typename != "SearchPost" or child.post is null:
            continue
        post = child.post
        if post.id is missing or post.id in seen:
            continue
        seen.add(post.id)
        emit(post.id, post.postTitle, post.subreddit, post.content,
             post.score, post.commentCount, post.url or post.permalink)
```

不要把广告、搜索导航、筛选器、推荐提示解析成帖子；遍历当前实际数组后报告已取得条数。

## 已知帖子 → 详情 → 评论

get_social_post_detail，request={platform:"reddit",postId:"真实帖子ID"}，解析 postsInfoByIds[]。用户要评论时再 get_social_post_comments，以同一 postId 查询。

```text
seen = set()
for tree in response.data.postInfoById.commentForest.trees or []:
    node = tree.node
    if node is not null and node.__typename == "Comment":
        if node.id is present and node.id not in seen:
            seen.add(node.id)
            emit(node.id, tree.parentId, tree.depth,
                 node.content.markdown, node.score)
    elif tree.more is not null:
        record_unloaded_range(tree.more)
    if tree has actual children array:
        visit(children, seen)
```

没有 children 不代表没有已返回的回复；扁平序列中按 parentId／depth 识别关系。遇到 more 占位或 hasNextPage 说明未覆盖范围，不按 childCount 虚构内容。产品反馈、购买需求和情绪只按真实样本归纳，不称为核实客户或完整民意。
