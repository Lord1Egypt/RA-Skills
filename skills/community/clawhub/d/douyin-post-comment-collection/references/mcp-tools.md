# MCP 调用说明

调用前核对实时工具定义。通过 `collect_domestic` 调用下列命令。返回已在本次工具响应中，不会自动生成同名本地 JSON 文件。

## 1. 作品链接转评论查询ID

已知作品链接调用：

```json
{"command": "fetch_content_detail", "request": {"plant": "dy", "link": "<用户提供的抖音作品链接>", "auto_cookie": true, "include_comments": false}}
```

工具：`fetch_content_detail`。`plant` 是真实键名，不改成 `platform`。不传用户未提供且不需要的 `cookies`、`token`、`use_proxy`。`auto_cookie` 表示匿名 Cookie 自动获取，不要求用户登录 Cookie。

成功时从实际 `data.post_id` 取得字符串ID，并核实对应原链接；如有包装层，按真实结构解析。昵称、正文和评论总数来自详情，不属于评论内容。

仅有分享短链时仍走此解析工具，不猜作品ID。短链失败则报告实际错误，向用户补要可访问的作品长链，不以关键词搜索替代指定作品。主页链接不是作品链接，应先请用户提供作品范围，不擅自展开整个账号。

该工具虽然声明 `include_comments`、`max_comment_pages`，但开启它们不保证响应中有评论列表。只有真实取得列表才计数，缺失时继续用专门评论工具；不要把 `comment_count` 当评论列表。本 Skill 默认用详情解析ID，再显式分页采评论。

已有搜索／详情结果中的有效 `videoId` 或 `aweme_id` 时直接使用，不重复查详情。字符串ID全程保留，禁止转换为浮点数。

## 2. 一级评论分页

工具：`get_dy_video_comments`。

```json
{"command": "get_dy_video_comments", "request": {"videoId": "<真实详情或搜索结果中的作品ID>", "page": 1, "timeout": 30}}
```

唯一必填项 `videoId:string`；可选 `page:number` 从1开始、`timeout:number`。当前工具没有 `cursor`、`count`、`pageSize`、`sort`、日期、点赞、评论ID或子评论游标参数，不自行添加。

优先读取 structuredContent；没有时解析文本 JSON。先识别响应中的 `code=200`、`success=true`，评论层 `data.status_code=0`。先检查工具 `isError` 与业务状态，再读取 `data.comments`；成功但没有列表不自动解释为零评论。

| 返回字段 | 用法 |
| --- | --- |
| `data.comments` | 本页一级评论；可能含 `reply_comment` 数组 |
| `data.has_more` | 是否可继续；区分0／false与字段缺失，不能用字符串真值误判 |
| `data.cursor` | 留存诊断与进度信息，不是当前工具入参 |
| `data.total` | 服务返回的统计数，不能用于宣称已采全或反推页数 |
| `data.consumed` | 若出现按实际语义处理，不放进用户评论字段或猜测报价 |

续页保持同一个 `videoId`，将 `page` 加1。即使响应返回 cursor=20，也应请求 page=2，而不是 page=20 或添加cursor参数。不要把小红书子评论分页规则套到抖音。

每页将一级评论与附带回复分开整理，按 `(aweme_id, cid)` 去重。跨页重复时合并已取得的回复，以较新快照更新互动数，不能将点赞或回复总数累加。同一文本不同ID仍是不同评论。

使用主文的停止条件。网络超时或临时服务错误最多重试同一页一次；失败保留已完成页和结果。认证／余额错误立即执行专门提醒。未明确成功的页不可标已完成，也不能先增加页码。

## 3. 楼中楼回复

从每条一级评论的 `reply_comment` 读取已附带的回复，用 `reply_comment_total` 记录声明回复量；两者不相等很常见。回复中的 `reply_id`、`reply_to_reply_id` 与父级容器共同用于恢复关系，具体映射见 [字段与导出](fields-export.md)。

当前已核对的评论工具仅暴露 videoId、page、timeout，没有独立楼中楼分页入参。未来若当前服务实际新增回复工具，先验证真实父评论ID、游标和停止标志，再启用；否则保留父评论ID、声明回复量与已取得回复数，标注“部分回复／待展开”。这些标识不等于已经有可调用的续采接口。

声明回复量为0时可以标“无声明回复”；数量缺失标“覆盖未知”。只有已取数量与声明量一致时可写“与本次声明数一致”，不能保证以后不会变化或不存在隐藏评论。

## 4. 用户明确要求关键词发现时

`search_dy_videos` 首次可用 `request={"keyword":"<关键词>","page":1}`。它是作品搜索，不是评论搜索；不要把评论关键词筛选发给作品搜索。

从真实返回的 `videoId` 或 `aweme_id` 取候选ID。本次原始结构路径为 `data.business_data[].data.aweme_info.aweme_id`，不是固定 `videoList`；列表可能混有非作品卡片，应过滤。搜索翻页遵循实时 Schema 的 searchId 规则，与评论 page 分页分开。

用户已有具体作品链接时无需先搜索。搜索后明确作品范围，再进入评论流程，不默认全搜全采。
