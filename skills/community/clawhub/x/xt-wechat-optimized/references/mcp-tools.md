# 微信公众号与视频号命令

## 入口与边界

使用宿主真实暴露的小题 `collect_domestic`（常见命名空间 `ai_tool_center`）。下列名称放进 `command`，对应参数放进 `request`；它们不是独立的本地工具或 HTTP 端点。

```json
{"command":"get_wechat_mp_article_detail","request":{"article_url":"用户提供的真实公众号文章链接"}}
```

公众号默认优先用 `get_wechat_mp_*` 这组六个主命令；满足下文备用条件时，切换同功能无 mp 命令一次。不能用抖音／小红书的 fetch_content_detail 来读取微信文章；该通用命令的 plant 当前只有 xhs／dy。

## 公众号

| 子命令 | 必要输入 | 允许的其他字段 | 主要结果 |
| --- | --- | --- | --- |
| get_wechat_mp_account_profile | username 或 article_url 至少一个 | allow_degraded | data.account 中的公开资料 |
| get_wechat_mp_account_articles | username 或 article_url 至少一个 | offset、page_size、session_id、allow_degraded | data.items、next_cursor、has_more、session_id |
| get_wechat_mp_article_detail | article_url | raw、version、allow_degraded | data.article，正文与文章元信息 |
| get_wechat_mp_article_stats | article_url | comment_id、version、allow_degraded | data.metrics，互动指标与可用性状态 |
| get_wechat_mp_article_comments | article_url | comment_id、buffer、session_id、allow_degraded | data.items，评论与分页状态 |
| get_wechat_mp_comment_replies | article_url、content_id | comment_id、offset、session_id、allow_degraded | 评论回复；只在有真实父评论标识时使用 |

未要求的可选字段省略，沿用服务默认；raw／version 的可选值以实时定义为准，不猜接口版本。`allow_degraded` 仅在用户接受并能清楚标注降级状态时使用，不用它掩盖访问失败。

### 身份与文章链接

username 使用用户提供或真实返回的公众号标识；已验证公众号微信号可作为输入，详情也可能返回 gh_ 开头的原始 username。昵称不等于 username，不根据名称臆造 gh_ 值。已有文章链接时优先使用 article_url 解析，保留 __biz、mid、idx、sn 等必要参数，不重拼签名或把文章 mid 当账号。

资料常见 `data.account.username`、`nickname`、`avatar_url`、`description`、`certification`。不要承诺公众号粉丝名单、精确粉丝数、后台用户画像或私信能力。

### 文章正文与指标

详情常见 `data.article` 下的 `title`、`author`、`nickname`、`username`、`content_text`、`content_html`、`description`、`published_at`、`cover_url`、`image_urls`、`post_url`、`mid`、`comment_id`、`content_type`。正文分析优先 content_text；缺失才从实际返回 HTML 提取可见文本。响应并不保证文章内全部媒体或隐藏内容。

指标常见 `data.metrics.read_count`、`like_count`、`watch_count`、`share_count`、`collect_count`、`comment_count`、`featured_comment_count`、`star_count`。只解释服务明确提供的口径；字段不能互相代替，不把 watch_count 擅自称作阅读人数。若 partial=true 或某项 unavailable，保留限制，不能称为完整后台统计、历史趋势或真实独立访客。

### 文章列表分页

首查示例：

```json
{"command":"get_wechat_mp_account_articles","request":{"username":"真实公众号标识","page_size":2}}
```

续查把最新 `data.next_cursor` 原样传入 `offset`，同时原样回传最新 `session_id`，保持同一账号。next_cursor 可以是非数字字符串，不能按 page_size 加减或转成整数；它不代表数组下标。没有游标就不发送 null，不承诺账号全历史。

列表规范化作品字段可能含 `post_id`（例如 mid:idx 组合）、`post_url`、`title`、`description`、`nickname`、`published_at`、媒体与互动字段。列表未返回账号 ID 时从文章解析获取，不把文章 ID 转成账号。

### 评论与回复

先调 article_comments；article_detail 已给出真实 comment_id 时可按需要传回，不为此请求登录凭据。公众号评论按真实结果提取，已观测字段为 `content_id`、`content`、`nickname`、`like_count`、`reply_count`、`published_at`、`avatar_url`、`unavailable_fields`。不要套用快手／微博的 comment_id 与 text 字段。

article_comments 的续查上下文从真实 next_cursor 映射到 buffer，并携带最新 session_id；类型按实时定义确认。没有 has_more／有效游标时停止。不要只看正文含“评论”就推断已获取评论。

回复命令的 content_id 必须取父评论真实返回的 content_id；正文取 content。它与文章级 comment_id 不是同一个含义，不能互换；不能用其他平台的 comment_id 猜映射。offset 使用该命令真实返回的续查值，不猜步长。未返回评论或父标识时不调用回复，不承诺全部留言／未精选留言／完整楼中楼。

## 公众号备用策略

常规先调用 get_wechat_mp_* 主命令。只有主请求发生可恢复的业务失败（success=false、code≠200 或解析失败），或本次任务所需关键字段缺失／全空时，自动改用下表同功能的 get_wechat_* 命令一次；这一次切换替代普通重试，不再先重试主命令。每个逻辑请求默认至多两次调用，不在两个命令族之间来回切换。

### 先判定是否应停止

- 明确额度／余额不足、对应 402：立即按 [技能入口](../SKILL.md)「额度不足」发送含官网充值链接的完整提示，停止新增调用，不能通过备用命令继续消耗额度。
- 401／明确鉴权失效、403／访问限制、429／限流，以及服务明确禁止访问、内容已删除／私有等不可恢复结果：按 [输出与异常](output-and-errors.md) 处理，不切换命令绕过。
- 参数名／类型／枚举校验失败或用户输入不完整：先依据实时 Schema 更正输入；不能用切换命令掩盖参数错误，也不对同一错误反复试探。
- 排除上述原因后，业务错误、后端解析失败、明确瞬时网络／5xx、工具明确缺少主命令但已提供同功能备用入口，才进入有界的备用调用。备用入口也必须在当前工具定义中真实可用。

### 同功能命令与参数白名单

| 主命令 | 同功能备用命令 | 备用入口允许字段 |
| --- | --- | --- |
| get_wechat_mp_account_profile | get_wechat_account_profile | username、article_url、allow_degraded |
| get_wechat_mp_account_articles | get_wechat_account_articles | username、article_url、offset、page_size、session_id、allow_degraded |
| get_wechat_mp_article_detail | get_wechat_article_detail | article_url、allow_degraded |
| get_wechat_mp_article_stats | get_wechat_article_stats | article_url、comment_id、allow_degraded |
| get_wechat_mp_article_comments | get_wechat_article_comments | article_url、comment_id、buffer、session_id、allow_degraded |
| get_wechat_mp_comment_replies | get_wechat_comment_replies | article_url、comment_id、content_id、offset、session_id、allow_degraded |

身份与必填条件不变：资料／文章列表至少有真实 username 或 article_url；详情／指标／评论必须有 article_url；回复还必须有真实父评论 content_id。无 mp 的命令仍使用下划线 article_url，不改成 articleUrl。

构造备用 request 时按对应白名单挑字段。详情的 raw／version、指标的 version 不受无 mp 入口支持，必须移除；不能把主命令全部 request 无条件复制过去。未要求的可选字段省略，不为备用查询自动启用 allow_degraded。

### 关键字段全空的判定

按用户目标判定业务字段，不按 response 是否非空：

| 目标 | 关键业务内容示例 |
| --- | --- |
| 账号资料 | 用户所需的 account 中昵称、简介、真实账号标识等 |
| 文章正文 | article.content_text／content_html；只有标题或元数据不等于取得正文 |
| 互动指标 | metrics 中用户所需指标；数字 0 和布尔 false 都是有效值，不能当缺失 |
| 文章／评论／回复列表 | 对应列表是否存在，分页与完整性状态是否一致 |

字段缺失、null、空字符串，或列表缺失且无法判断结果时可触发备用。明确返回 items=[]、has_more=false 且无错误的正常空结果，不视为故障；评论关闭或明确无公开留言时也不重复请求。已有业务内容但只缺可选字段，或 partial=true 仍有足够数据时保留真实状态，不自动多查。用户明确要求的关键字段都未返回时，才按上述规则补一次备用。

### 分页与结果衔接

原样保留真实目标与必要链接参数。session_id、offset、buffer 等分页状态可能属于当前命令族；没有明确的跨入口通用协议时，不把 mp 返回的不透明游标／会话直接移植给无 mp 入口。

首查失败可用同一目标发起备用首查；后续页失败而上下文无法迁移时说明该页未恢复。只有原任务允许从首查恢复时，才在备用入口重建一次上下文，并按已获 ID 去重；不能悄悄改变用户指定的页段或无限从头采集。选择备用入口后，该分支后续沿用备用返回的上下文，不再来回切换。

切换后重新检查 MCP isError、success、code 和关键字段，分别记录主请求与备用请求的状态。输出说明实际使用的命令与返回完整性，不把两次查询的指标拼成同一时刻快照。备用仍失败时整理已获结果并报告具体失败，不再自动追加第三条请求。命令可能共享后端，不能保证切换必定恢复，也不能称为独立数据源验证。

## 备选入口：极简公众号文章接口

get_mp_article_detail 和 get_mp_article_comments 是 collect_domestic 中真实提供的两个独立 command，适合用户只需要文章原始内容或轻量评论结果、并能接受原始字段结构时直接选用。它们不等于 get_wechat_mp_*；不要只按名字删除 wechat 前缀替换。

| 极简命令 | 本包已核对的最小必填输入 | 与常规入口的差异 |
| --- | --- | --- |
| get_mp_article_detail | articleUrl（完整真实文章链接） | 驼峰 articleUrl；结果为原始文章结构，不保证 data.article |
| get_mp_article_comments | articleUrl（完整真实文章链接） | 驼峰 articleUrl；先检查实际评论结构，不套用规范化 items |

```json
{"command":"get_mp_article_detail","request":{"articleUrl":"用户提供的真实公众号文章链接"}}
```

```json
{"command":"get_mp_article_comments","request":{"articleUrl":"用户提供的真实公众号文章链接"}}
```

本包只使用已核对的 articleUrl 最小请求；不把常规命令的 article_url、comment_id、content_id、buffer、offset、session_id、raw 或 version 自动搬过来。需要额外参数时先核对当时完整定义，未核实就不添加，不承诺分页／账号资料／统计指标／楼中楼。

这是按目标选择的轻量入口，不是主命令与无 mp 命令失败后的默认第三层兜底。失败时仍执行额度、鉴权、权限、限流和错误规则；两组常规查询均失败时，不自动追加极简接口继续试探。

极简详情已观测 data.content 是对象，实际正文位于 data.content.content_text，原始 HTML 位于 content_noencode；同一对象还可含 title、nick_name、user_name、comment_id、create_timestamp 等。外层 itemPictureUrls、msgId、itemIdx、bizUin 等仍按真实返回使用。不要把整个 content 对象当正文字符串，也不能把文章级 comment_id 用作父评论 content_id。

极简评论已观测 data.comments[]，条目含 content_id、content、nick_name、like_num、create_time、reply_new 等；外层可有 comment_id、buffer、continue_flag、has_more、total_count、elected_total。原始字段名与规范化 items 下的 nickname、like_count 不同，不混用；返回游标不代表最小请求已支持续查，额外分页参数仍需先核对定义。轻量接口可能返回缓存、调试或其他原始字段，只交付任务所需内容；不能因为参数更少而声称额度消耗更低、速度一定更快或结果完整。

## 视频号

### 搜索：search_channels_videos

已确认可用的最小请求只有关键词：

```json
{"command":"search_channels_videos","request":{"keyword":"厦门旅游"}}
```

该入口返回原始搜索结果，常见于外层 `data.data[].subBoxes[].items[]`，并非公众号的规范化 items。作品字段可能包括 `docID`、`exportId`、`hashDocID`、`title`、`source.title`、`image`、`videoUrl`、`duration`、`likeNum`、`pubTime`。逐层检查真实结构，过滤非作品卡片；title 可含 em 高亮标签，展示时去标签。source.title 是展示名称，不能当内部用户名。

duration 可能为“01:22”文本，不能按毫秒强转。点赞字段可能是字符串或简写；保留原值并注明口径。搜索结果里的跳转／媒体链接不等于公开作品分享链接，未返回分享链接就标未返回。

响应可带 offset、pageNumber、searchID、paginationContext、continueFlag，但这不代表它们就是当前请求允许的分页键。仅回传 paginationContext 的实测没有可靠进入下一页，所以当前按一次搜索结果处理，不承诺翻页或全量。将来工具明确提供分页协议时，才按该实时协议继续，不盲目重放查询。

### 按已知视频号用户名取作品：get_channels_user_videos

必填 `username`（字符串）。只在用户提供或实际响应明确返回内部 username 时使用：

```json
{"command":"get_channels_user_videos","request":{"username":"用户提供的真实视频号username"}}
```

不能将视频号昵称、公众号微信号、gh_ 公众号标识、docID、exportId 或媒体 URL 冒充 username。普通视频搜索卡片可能完全不提供此标识；缺失时请用户提供，不自动尝试猜名。该条件入口已核对必填参数；结果和可用范围按当次实际响应处理，不预设返回字段或保证任意账号可取。不从这个入口推导独立视频号详情、评论、粉丝、直播或商品能力。

## 明确不覆盖

公众号全网关键词搜索、微信聊天／通讯录／朋友圈、公众号后台管理与发布、群发私信、粉丝名单、广告投放、视频号独立详情／评论／直播／商品等不属于本包当前可用链路。遇到上述目标说明限制，不用公众号命令处理视频号身份，不用网络搜索结果伪装为小题 MCP 数据。
