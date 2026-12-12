# 小题 MCP 工具与参数

本文件说明小题AI工具中心 MCP 的小红书查询命令、参数枚举和分页规则。调用时使用下列精确字段名与可选值；服务定义有明确变化时，按实际工具定义和返回处理，不逐个试错枚举。示例中的占位符须替换为用户输入或实际返回值，示例不代表查询结果。

## 目录

- 唯一业务调用入口
- 关键词搜索
- 笔记详情
- 笔记评论
- 搜索博主、解析主页与主页作品
- 搜索其他平台热点
- 字段流

## 唯一业务调用入口

调用实际暴露的 `collect_domestic`（当前完整名 `mcp__ai_tool_center__collect_domestic`），结构为：

```json
{"command":"<下列子命令>","request":{}}
```

子命令不是独立 MCP 工具，不把它们拼成不存在的工具名。不使用 Shell、curl、Python HTTP 请求或本地代理模拟 MCP 调用。若其他宿主确实独立暴露了来源属于同一小题服务的工具，只按该宿主真实定义使用，不能假设独立入口必然存在。

| command | 必填字段 | 允许的 request 字段 |
| --- | --- | --- |
| `xhs_keywordSearchWork` | `keyword` | `keyword`, `noteTime`, `sort`, `page`, `pageSize`, `noteType`, `fetchAll`, `timeout` |
| `fetch_content_detail` | `link`, `plant` | `link`, `plant`, `token`, `include_comments`, `max_comment_pages`, `cookies`, `auto_cookie`, `use_proxy` |
| `get_xhs_note_comments` | `noteId` | `noteId`, `lastCursor`, `sort`, `timeout` |
| `get_xhs_user_by_keyword` | `keyword` | `keyword`, `page`, `pageSize`, `timeout` |
| `parse_xhs_user_summary` | `url` | `url`, `lastCursor`, `platform`, `timeout`, `cookies`, `use_proxy` |
| `get_user_notes` | `userId` | `plant`, `userId`, `lastCursor`, `platform`, `timeout` |
| `HotTopic` | 无 | `plants`, `force_refresh` |

上表列出精确字段名；常用枚举、默认值和映射见下文。`plant`、`plants`、`platform` 是不同字段，不互换。小红书单篇详情及主页笔记使用 `plant="xhs"`。未说明的可选参数以实时定义为准；没有依据时省略，不自行发明。

## 关键词搜索

```json
{"command":"xhs_keywordSearchWork","request":{"keyword":"厦门旅游","noteTime":"一周内","sort":"最多点赞","noteType":"图文","page":1,"pageSize":20,"fetchAll":false}}
```

示例表示“近一周的图文，按点赞排序”，只在用户目标对应时采用。完整可选值如下，均为精确字符串：

| 参数 | 可选值 | 默认值 |
| --- | --- | --- |
| `noteTime` | `不限`、`一天内`、`24小时内`、`一周内`、`7天内`、`一月内`、`30天内`、`半年内`、`六个月内` | `不限` |
| `sort` | `综合`、`最多点赞`、`点赞最多`、`最多互动`、`互动最多`、`最新发布`、`最新`、`最多评论`、`评论最多`、`最多收藏`、`收藏最多` | `综合` |
| `noteType` | `不限`、`全部`、`图文`、`图片`、`视频` | `不限` |

优先使用 `一天内`、`一周内`、`一月内`、`半年内` 等时间写法；排序优先使用 `综合`、`最多点赞`、`最多互动`、`最新发布`、`最多评论`、`最多收藏`；类型优先使用 `不限`、`图文`、`视频`。同一接口也接受表内的其余写法，不将这些中文枚举传给评论命令的 `sort`。

`page` 为从 1 开始的整数，`pageSize` 为正整数（默认 20）；同一轮保持页大小和筛选条件不变，不因最后一页剩余数量而更改 pageSize。`fetchAll` 为布尔值，本技能保持 false。`timeout` 为整数秒，默认 30，范围为 1–120。

未指定筛选时采用默认值，不默认改为热门或近一周。精确日期或互动门槛不属于声明的请求字段，获取数据后按实际返回筛选。“上个月”“本月”不是 `noteTime` 枚举，不能用“一月内”替代；先选能覆盖目标区间的时间范围，无法确认时用“不限”，再根据真实发布时间筛选。

## 笔记详情

```json
{"command":"fetch_content_detail","request":{"link":"<真实完整笔记链接或分享短链>","plant":"xhs","include_comments":false}}
```

仅有笔记 ID 而无链接时，先复用用户提供或真实返回的链接；未取得有效链接则说明输入不足，不拼造签名短链。主页链接不能交给单篇详情命令。不要传小题 Key 到 `token`。本技能不索取或主动设置 cookies、auto_cookie、use_proxy 来绕过访问限制。

详情加少量评论快析时，改为 `include_comments=true` 并显式设置 `max_comment_pages`：

```json
{"command":"fetch_content_detail","request":{"link":"<真实完整笔记链接或分享短链>","plant":"xhs","include_comments":true,"max_comment_pages":1}}
```

`include_comments` 为布尔值；`max_comment_pages` 为整数页数上限，快析建议从 1 页开始，不是评论条数。不要把 0 当作“全部”或“不限”。此命令没有 `sort` 或 `lastCursor` 参数；用户需要指定评论排序或独立分页时，使用下一节的评论命令。

## 笔记评论

```json
{"command":"get_xhs_note_comments","request":{"noteId":"<用户提供或真实返回的笔记ID>","sort":"like_count"}}
```

示例用于按点赞最多取评论。按用户目标选择下列英文枚举；未指定时默认 `latest`：

| `sort` 值 | 含义 |
| --- | --- |
| `latest` | 最新评论（接口默认） |
| `normal` | 平台默认排序 |
| `like_count` | 点赞最多 |

`normal` 是一种排序方式，不是该参数的默认值。不要传 `hot`、`time`、中文搜索排序或数字。`timeout` 为整数秒，默认 120，范围为 1–300。

### 评论分页映射

首请求省略 `lastCursor`。从本次实际响应识别 `next_cursor` 所在层级，记录其字段路径，将值原样传给同一命令下一页的 `request.lastCursor`。**响应 `next_cursor` → 请求 `lastCursor`**；请求不能写 `next_cursor` 或 `nextCursor`，也不能因响应没有 `lastCursor` 就判断结束。

```json
{"command":"get_xhs_note_comments","request":{"noteId":"<同一真实笔记ID>","sort":"like_count","lastCursor":"<上一页实际返回的 next_cursor 值>"}}
```

翻页保持 `noteId` 和 `sort` 不变。改变排序时从首页开始，不能沿用此前排序的游标。无游标、明确末页、重复游标等停止条件见 @references/output-and-errors.md。若实际返回改用其他字段，依据实际返回及明确说明记录映射，不将 `next_cursor` 改写为 `nextCursor`，不从最后一条评论 ID 推算游标。

### 一级评论自带回复

| 响应字段 | 含义与用法 |
| --- | --- |
| `sub_comment_count` | 该一级评论的子评论数量；不等于本次已返回的回复条数 |
| `sub_comments` | 该一级评论已附带的回复列表；保留父子关联，可直接分析 |

按实际返回记录字段路径，一级评论与子评论分别去重、统计样本量；缺失字段标记“未返回”，不默认为 0 或空。`sub_comments` 可能只覆盖部分回复；列表长度小于 `sub_comment_count` 时说明回复未完整返回，空列表也不证明回复数为 0。此命令没有独立子评论 ID／子评论游标参数，不承诺补齐全部楼中楼，不编造专用接口。

## 搜索博主、解析主页与主页作品

```json
{"command":"get_xhs_user_by_keyword","request":{"keyword":"厦门探店"}}
```

```json
{"command":"parse_xhs_user_summary","request":{"url":"<真实完整博主主页链接>"}}
```

```json
{"command":"get_user_notes","request":{"plant":"xhs","userId":"<用户提供或真实返回的账号ID>"}}
```

名字相同不等于同一账号；用用户提供的链接或返回中的账号 ID 核对。缺主页链接时不将用户名或用户 ID 拼成“已验证链接”。详情返回已含足够作者信息时无需额外查主页。

## 搜索其他平台热点

**当前 `HotTopic` 不含小红书热榜数据。** `plants` 为平台字符串数组，可选值如下；省略时由上游使用默认平台，`force_refresh` 为布尔值，只在确需刷新时设置 true。

| `plants` 元素 | 平台 |
| --- | --- |
| `bd` | 百度 |
| `bilibili` | B 站 |
| `dy` | 抖音 |
| `wb` | 微博 |

用户需要百度、B 站、抖音或微博热点时使用此命令，注明真实平台来源。不要传 `xhs`，也不要将其他平台榜单标为“小红书热榜”。

## 字段流

| 上游实际取得的信息 | 下游用途 | 精确字段名 |
| --- | --- | --- |
| 用户输入的搜索词 | 搜笔记／博主 | `request.keyword` |
| 笔记真实链接 | 笔记详情 | `request.link` |
| 笔记 ID | 评论 | `request.noteId` |
| 博主主页完整链接 | 主页解析 | `request.url` |
| 博主用户 ID | 主页作品 | `request.userId` |
| 评论响应的 `next_cursor`（层级按本次返回确认） | 同一笔记、同一排序的评论下一页 | 原值 → `request.lastCursor` |
| 主页作品实际返回的后续游标 | 同一命令下一页 | 按本次响应确认字段映射 → `request.lastCursor`；不套用评论响应层级 |

ID 以字符串保存。请求字段与响应字段不要求同名；评论采用上表明确映射，实际嵌套路径及其他命令响应字段根据本次返回识别并记录。
