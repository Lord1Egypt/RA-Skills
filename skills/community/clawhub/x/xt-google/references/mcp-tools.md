# 小题 MCP：Google 命令与已确认参数

## 证据与使用范围

2026-12-07 当前会话的 `collect_overseas.command` 枚举包含下表 14 个 Google 命令及 `query_collection_task`。工具说明正文未同步提供 Google 的完整参数表；本包使用实际调用的必填缺项和类型校验、最小业务调用建立参数说明，不把命令名推断成完整 Schema。此处不穷举未经确认的可选项、国家编码表、往返枚举或分页参数。

执行任务时优先使用当前宿主提供的具体 Schema。若只有泛化的 `request: object`，可使用下表已确认的最小输入。若任务依赖本表以外的参数，只从明确的服务文档、实时具体 Schema 或有明确字段／枚举信息的校验错误补充；不能靠请求成功来推断未知参数生效，上游可能忽略未知字段。不要为普通查询重跑本次开发用的空请求或 null 校验。

## 唯一业务入口

```json
{"command":"search_google","request":{"keyword":"OpenAI official website"}}
```

调用 `mcp__ai_tool_center__collect_overseas`。不能把命令拼接为不存在的 `mcp__ai_tool_center__search_google`；不能用 Shell、curl、Python HTTP 或本地代理模拟 MCP 业务调用。直接读本次 MCP 返回，不寻找所谓同名本地 JSON 文件。

## 精确必填字段

| command | request 必填字段 | 已确认的类型／限制 |
| --- | --- | --- |
| `search_google` | `keyword` | 搜索词；最小字符串请求已实际提交并返回任务 |
| `search_google_ai` | `url`, `prompt` | 均为字符串；适用 URL 形式未独立实测确认，不能宣称任意网页可用 |
| `search_google_maps` | `country`, `keyword` | 均为字符串；`country="us"` 已实测返回商家数据，完整编码表未确认 |
| `get_google_maps_place` | `url` | 用户提供或真实返回的地点 URL |
| `get_google_maps_by_cid` | `cid` | 真实 CID，按字符串保留，避免大整数精度丢失 |
| `get_google_maps_by_place_id` | `placeId` | 真实 Place ID；精确驼峰字段 |
| `get_google_maps_reviews` | `url` | 真实地点 URL，不传自造 `place_id` 或 `reviewId` |
| `search_google_shopping` | `keyword`, `country` | 均为字符串；`country="us"` 已提交实测，完整编码表未确认 |
| `get_google_shopping_product` | `url` | 真实 Google Shopping 商品 URL；不假定商户站链接可替代 |
| `search_google_flights` | `origin`, `destination`, `tripType`, `adults` | 前三项为字符串，`adults` 为整数；`tripType` 的业务可选值和日期字段未确认 |
| `get_google_flights_itinerary` | `url` | 真实 Google Flights 行程 URL |
| `search_google_hotels` | `searchTerm`, `checkInDate`, `checkOutDate`, `guestNumber` | 前三项为字符串，`guestNumber` 为整数；日期格式的业务校验未独立验证 |
| `search_google_hotels_by_url` | `url` | 真实 Google Hotels 搜索结果 URL，保留其日期等条件 |
| `get_google_hotels_detail` | `url` | 真实 Google Hotels 酒店详情 URL |
| `query_collection_task` | `taskId` | 从响应 `data.task_id` 原样取得；该映射已实测被服务接受 |

“必填字段校验通过”“成功提交任务”“取得最终数据”是三种状态。上表确认了命令存在与最小必填字段，不代表 14 条链路都已取得最终业务数据。可选字段如语言、结果数、排序、地理编码、币种、日期、页码和超时均不从其他接口复制。

## 网页、地图、购物最小调用

```json
{"command":"search_google","request":{"keyword":"UK pet supplies distributors official website"}}
```

```json
{"command":"search_google_maps","request":{"country":"us","keyword":"coffee shops Seattle"}}
```

```json
{"command":"search_google_shopping","request":{"keyword":"wireless mouse","country":"us"}}
```

以上仅为输入示例，不代表已获取结果。其他国家按当前具体定义取编码；用户给出国家名称而编码规则不明确时，不能仅凭惯例假定该服务使用 ISO 两位码。网页搜索不在已确认最小输入中支持国家参数；把地区写进关键词只能作为检索线索，不能说已锁定 Google 国家站点。

## 地点、评论及详情调用

以下占位符必须替换为用户提供或本次真实返回的值：

```json
{"command":"get_google_maps_place","request":{"url":"<真实地点URL>"}}
```

```json
{"command":"get_google_maps_by_cid","request":{"cid":"<真实CID>"}}
```

```json
{"command":"get_google_maps_by_place_id","request":{"placeId":"<真实Place ID>"}}
```

```json
{"command":"get_google_maps_reviews","request":{"url":"<真实地点URL>"}}
```

```json
{"command":"get_google_shopping_product","request":{"url":"<真实Google Shopping商品URL>"}}
```

各 URL 命令只传 `url` 即为已确认的最小结构。不要无依据附加 `country`、`sort`、`page`、`timeout`。仅有商家名称时先搜索核对身份；同名商家不直接合并。仅有 CID／Place ID 且需要评论时，先详情取得实际地点 URL，再查评论；不能拼造 URL。

本次 Maps 搜索成功响应为 `data.collection_status="completed"`，记录列表位于 `data.items`；商家记录实际可含 `name`、`address`、`url`、`cid`、`place_id`、`rating`、`reviews_count`、`open_website`、`open_hours`、`top_reviews` 与 `reviews_snippets`。这些是本次已观察的返回字段，不保证每次存在。返回 `place_id` → 下游请求 `placeId`，两者拼写不同。只需少量评论快析且附带内容足够时直接分析 `top_reviews`，不额外查询。

## AI 搜索

```json
{"command":"search_google_ai","request":{"url":"<用户提供或工具返回的有效Google AI搜索URL>","prompt":"<本次实际问题>"}}
```

此命令必填的是 `url` 与 `prompt`，不是 `keyword`。URL 的支持形式未确认时，说明缺项并使用普通 Google 搜索完成可做的部分；标为普通网页搜索，不宣称已调用 AI Mode。不能把任意官网 URL 当作该命令已支持的输入。

## 航班与酒店

航班最小字段结构已确认，但无法从当前泛化 Schema 确认 `tripType` 的业务枚举、出发／返回日期字段和机场标识规则。不要填猜测值或发送丢失用户日期要求的航班请求。用户有真实 Google Flights 行程链接时使用：

```json
{"command":"get_google_flights_itinerary","request":{"url":"<真实Google Flights行程URL>"}}
```

若需要按条件搜索，先取得当前服务的具体枚举和日期参数说明，再构造 `search_google_flights`；无法取得时如实说明这条条件搜索链路受限，请用户提供包含条件的真实链接。不能把 `tripType` 的“字符串类型”当作任何字符串都具备业务含义。

酒店需把用户自然语言入住／离店时间明确为绝对日期，确认离店晚于入住、人数为正整数。以下以 `YYYY-MM-DD` 表达用户日期，是待上游业务校验的最小调用示例；该格式不是本次已验证的服务契约。若运行时没有更具体定义，可做一次有真实业务目的的请求，收到明确日期格式错误后只按返回说明修正一次，不能轮流试多种格式。

```json
{"command":"search_google_hotels","request":{"searchTerm":"Tokyo","checkInDate":"2027-01-15","checkOutDate":"2027-01-17","guestNumber":2}}
```

```json
{"command":"search_google_hotels_by_url","request":{"url":"<真实Google Hotels搜索结果URL>"}}
```

```json
{"command":"get_google_hotels_detail","request":{"url":"<真实Google Hotels酒店详情URL>"}}
```

不凭命令名承诺星级、房型、税费、行李、退改、币种筛选或报价完整性。用户条件必须在请求中有依据地表达，或在响应中能核实；否则输出“该条件未验证”。

## 字段流与异步

| 来源 | 下游请求 | 规则 |
| --- | --- | --- |
| 用户关键词 | `request.keyword` | 网页、地图、购物使用；酒店用不同字段 `searchTerm` |
| 用户／真实结果的地点链接 | `get_google_maps_place`／`get_google_maps_reviews` 的 `request.url` | 不替换为 `link` |
| 真实 CID | `request.cid` | 不与 Place ID 混用 |
| 真实 Place ID | `request.placeId` | 不写成 `place_id` |
| 商品、航班、酒店对应真实链接 | 各详情命令的 `request.url` | 核对链接类型，保留必要查询条件 |
| 异步响应 `data.task_id` | `query_collection_task.request.taskId` | 保留原值，请求与响应字段名不同 |
| 响应 `paginationContext` | 续采上下文 | 原样保留到断点；只有当前命令明确支持同名请求参数时才回传 |

实测 Google 网页搜索可返回 `success=true, code=202`，`data` 中包含 `collection_status="pending"`、`task_id`、`retry_after`、`query_command="query_collection_task"`。`query_url` 是服务内部提示，不是可绕开 MCP 的调用授权。

实测购物搜索也可能返回 `success=false, code=504`，`data.error_code="TASK_PENDING"` 且附带 `task_id`。该次等待超时不等于采集任务最终失败，应查询原任务；不能以 `retryable=false` 为理由重新提交搜索。

```json
{"command":"query_collection_task","request":{"taskId":"<上一响应的data.task_id>"}}
```

下一步按 [异步与异常](output-and-errors.md) 处理。任务 ID、分页上下文不混用，不把 `task_id` 错写成请求字段。
