# FeedWe REST API 速查（Agent Skill 参考）

Base URL: `https://feedwe.top`
鉴权 Header: `x-api-key: <FEEDWE_API_KEY>`

## 1. 获取跨平台监控来源列表
`GET /api/v1/sources`

| 参数 | 说明 |
| --- | --- |
| `platform` | 可选，逗号分隔：`WECHAT`, `XIAOHONGSHU`, `X`, `WEIBO`, `DOUYIN`, `WECHAT_CHANNEL` |
| `group` | 可选，按自定义分组名称筛选 |
| `includeInactive` | 可选，传 `1` 包含已暂停订阅 |

## 2. 获取跨 6 平台最新监控内容
`GET /api/v1/contents`

| 参数 | 说明 |
| --- | --- |
| `platform` | 可选，多平台逗号分隔 |
| `group` | 可选，按订阅分组筛选 |
| `sourceId` | 可选，按来源 ID 筛选（逗号分隔） |
| `q` | 可选，标题/摘要/正文模糊搜索 |
| `since` | 可选，起始时间（`YYYY-MM-DD` 或 ISO 8601） |
| `limit` | 可选，每页条数，默认 20，最大 50 |
| `cursor` | 可选，上一页返回的 `nextCursor` |

## 3. 获取单篇微信公众号完整正文
`GET /api/v1/articles/detail`

| 参数 | 说明 |
| --- | --- |
| `id` | 文章 ID（`/api/v1/contents` 返回的 `item.id`） |
| `url` | 公众号文章 URL（未传 `id` 时使用） |
