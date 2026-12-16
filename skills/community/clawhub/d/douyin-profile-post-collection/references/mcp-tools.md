# MCP 调用与分页

服务为 `ai-tool-center`。下列名称为服务的真实工具名；宿主可能添加 `mcp__ai_tool_center__` 前缀，按当前注册名称调用。参数须以实时 Schema 为准，不自行转换成未验证 HTTP 业务接口。

## 首屏

工具 `get_douyin_user_posts`：

```json
{"request":{"profile_url":"https://www.douyin.com/user/<真实账号标识>","max_cursor":0,"count":20,"sort_type":0,"channel":"normal","allow_degraded":false}}
```

也可用 `sec_user_id` 替代 `profile_url`；优先只传一种账号定位参数。`sec_user_id` 不是抖音号，Schema 允许字母、数字、下划线、连字符，长度1～128。

| 参数 | 实时定义核对结果 |
| --- | --- |
| `profile_url` | 标准主页链接；主帖工具未声明短链支持 |
| `sec_user_id` | `/user/` 后的真实账号标识 |
| `max_cursor` | 整数，首屏0；续页使用返回值，不自行计算 |
| `session_id` | 首屏省略；续页取最新返回值，32位小写十六进制字符串 |
| `count` | 整数1～20，默认20；同一会话固定 |
| `sort_type` | 0最新、1热门；默认0 |
| `channel` | `normal` 或 `lite`，默认 `normal`；不得悄悄切换 |
| `allow_degraded` | 默认false；只有用户接受缺字段结果才改true，并作为新范围处理 |

接口没有 `page`、`pages`、日期、关键词或点赞阈值参数。用户要5页表示最多调用5次有效分页，不是传 `pages=5`；原参考包的1～10页限制、约20条固定产量和点数结算规则均不适用。

## 续页

```json
{"request":{"profile_url":"https://www.douyin.com/user/<同一账号>","max_cursor":1793977041000,"session_id":"<上一页实际返回值>","count":20,"sort_type":0,"channel":"normal","allow_degraded":false}}
```

以上游标只说明字段形态，禁止复制示例值执行。每次都用刚收到的 `data.next_cursor` 与 `data.session_id`，其他参数不变。整数游标超过宿主安全整数范围时采用无损解析能力；不能四舍五入后提交。

## 响应

优先使用 MCP `structuredContent`；没有时解析 `content` 内文本 JSON，不把两个副本算两页。直接 JSON-RPC 调用时先去掉 `result` 包装。确认 `isError` 非true、无 JSON-RPC error 且业务成功后，读取 `data.items`。本次成功响应为 `code=200, success=true`；缺失列表或错误不能当零作品。

分页与质量字段位于 `data`：`session_id`、`next_cursor`、`has_more`、`partial`、`collection_complete`、`unavailable_fields`、`restarted`、`used_fallback`、`cache_hit`、`collected_at`、`request_id`。`restart_required` 若出现优先按主文处理。布尔值须区分false、缺失与字符串，不用一般真值强转。

`consumed` 若出现只按已知含义记录；本次未验证其单位或完整计费规则，不能据此宣称价格、预扣、退款或免费额度。

## 主页短链与账号发现

`parse_dy_user_summary`：`{"request":{"url":"<真实主页分享链接>"}}`，Schema 声明支持主页长链和 `v.douyin.com`。从实际结构取得标准主页或账号标识，不假设固定字段路径。摘要不是完整主帖列表，不能替代分页工具。

用户明确要求先找账号时，可用 `search_dy_users`：`{"request":{"keyword":"<关键词>","page":1}}`。实测账号信息在 `data.business_data[].data.raw_data` 的 JSON 字符串内 `user_info`，其 `sec_uid` 可用于主帖采集；其他返回结构以实际为准。核对昵称、抖音号、认证等，重名时让用户选目标，不自动批量采集候选账号。

## 2026-11-07 实测范围

已使用实际 MCP 连接完成鉴权、`tools/list`、公开账号搜索及连续两页主帖采集。测试目标“人民日报”，账号标识来自真实搜索结果，`count=2, sort_type=0, channel=normal, allow_degraded=false`。

| 页 | 返回条数 | next_cursor | has_more | partial | collection_complete |
| --- | ---: | ---: | --- | --- | --- |
| 1 | 2 | 1793977041000 | true | false | false |
| 2 | 2 | 1793973308000 | true | false | false |

两页4条作品ID无重复，作者一致；第二页真实携带第一页会话与游标成功。主动达到测试页数上限停止，没有验证翻到底。逐条 `profile_url`、`image_urls` 为null且列入 `unavailable_fields`，`play_count` 均返回0。不能由此推断账号无图文或真实零播放。

尚未实测：短链解析、热门排序、lite、降级、图文样本、失效会话、收费错误及全量结束。相应参数依据实时 Schema，行为规则不能描述为已实测成功。
