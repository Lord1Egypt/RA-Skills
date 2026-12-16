# 小题 MCP 工具与参数

公众号数据通过 `mcp__ai_tool_center__collect_domestic` 获取。顶层传 `command` 和 `request`。

| 任务 | command | request |
| --- | --- | --- |
| 读取账号文章列表 | `get_wechat_mp_account_articles` | `username` 或 `article_url` 至少一个，按需传 `page_size`。续页传 `offset`、`session_id` |
| 核对公众号归属 | `get_wechat_mp_account_profile` | `username` 或 `article_url` 至少一个 |
| 获取单篇文章详情 | `get_wechat_mp_article_detail` | `article_url` |
| 获取单篇文章互动指标 | `get_wechat_mp_article_stats` | `article_url` |

`username` 使用实际公众号微信号或已核实的原始 ID。用户提供的是显示昵称时，先用该号文章链接确认归属。保留文章原始标识与链接，转发的帖子、摘要页或截图先确认真实公众号原文。

## 读取账号文章与翻页

首屏示例：

```json
{
  "command": "get_wechat_mp_account_articles",
  "request": {
    "article_url": "<该公众号任一真实文章链接>",
    "page_size": 10
  }
}
```

- 首屏省略续页值。从 `data.items` 读取当前页，保留 `post_id`、`post_url`、`title`、`description` 和 `published_at` 中实际返回的字段。
- 当 `data.has_more` 为真且有可用的 `data.next_cursor` 与 `data.session_id` 时，下一页保持账号和查询条件一致，将 `next_cursor` **原样**放到 `request.offset`，并传回最新 `session_id`。游标是服务返回的续页值，可为不透明字符串，不能按条数自行计算。
- 达到取样上限、已覆盖所需时间范围、服务表示无更多、游标缺失或重复、连续页面没有新增时结束。基于日期停止前，先确认列表确实按时间倒序。结果不足时说明实际范围；扩大日期或账号前先确认用户是否需要。
- 同一账号或文章的请求按任务顺序推进。收到“请求正在处理中”时保留原参数，等已有请求结束再处理后续步骤。不得用并发或反复发送同一请求来补量。

## 读取详情与互动

```json
{
  "command": "get_wechat_mp_article_stats",
  "request": {"article_url": "<真实文章链接>"}
}
```

- 正文、作者、账号名和发布时间按 `data.article` 中实际返回的字段读取，优先使用 `content_text`。账号资料在 `data.account`，缺昵称时可用同一账号经核对的名称。
- 互动从 `data.metrics` 读取，例如 `read_count`、`like_count`、`share_count`、`collect_count`、`comment_count`。当任务只需要标题清单时，按需读取列表，避免逐篇查指标。查阅读排行或阅读门槛时才为候选补数据。
- 核对 MCP 层错误及业务 `success`、`code`。成功响应通常为 `success: true`、`code: 200`，仍要检查 `partial`、`unavailable_fields` 与实际数据。保留有效结果和 `collected_at`，将未返回或 `null` 标为未取得，真实 `0` 保留。
- 以实际返回的指标名和口径排序。列表中的 `play_count` 与公众号阅读数分别处理。响应直接用于整理，需导出时由客户端实际生成文件。
