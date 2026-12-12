# Amazon MCP 工具与参数

调用前先从当前客户端真实工具列表发现操作名为 `collect_commerce` 的工具，并读取其 Schema。已验证的工具名示例为：

- 豆包工作：`mcp__ai_tool_center__collect_commerce`
- WorkBuddy：`mcp__xt-ai-tool-center-oauth__collect_commerce`

以上只是客户端示例，不是固定唯一名称。确认当前工具的 `command` 枚举包含下表五个 Amazon 子命令后，使用当前实际暴露的完整工具名，调用结构为：

```json
{"command":"<Amazon 子命令>","request":{}}
```

子命令不是独立 MCP 工具，不把它们拼成不存在的工具名。不使用 Shell、curl、Python HTTP 请求或本地代理模拟调用。下面的示例只说明结构，不代表已执行查询。

## Amazon 子命令索引

| command | 必填字段 | 已确认可选字段 |
|---|---|---|
| `search_amazon_products` | `keyword` | `country`, `sortBy`, `productCondition`, `isPrime`, `dealsAndDiscounts`, `page`, `timeout` |
| `get_amazon_product_detail` | `asin` | `country`, `timeout` |
| `get_amazon_category_products` | `categoryId` | `country`, `sortBy`, `page`, `timeout` |
| `get_amazon_best_sellers` | `category` | `country`, `page`, `timeout` |
| `get_amazon_top_reviews` | `asin` | `country`, `timeout` |

参数表以当前实际 Schema 为准；五个 Amazon 子命令必须存在于 `command` 枚举中。未确认的可选枚举省略，不逐个试错。

## 可选参数使用规则

以下枚举按当前工具定义使用：

- `sortBy`：`RELEVANCE`、`LOWEST_PRICE`、`HIGHEST_PRICE`、`REVIEWS`、`NEWEST`、`BEST_SELLERS`；
- `productCondition`：`ALL`、`NEW`、`USED`、`RENEWED`、`COLLECTIBLE`；
- `dealsAndDiscounts`：`NONE`、`ALL_DISCOUNTS`、`TODAYS_DEALS`。

只有用户明确提出对应排序、状态或优惠筛选时才传入；始终使用工具定义中的原值，不通过连续改值来试探。若当前工具 Schema 与本文件不同，以当前 Schema 为准。`isPrime` 的可选值未确定时省略。

## 调用结构示例

```json
{"command":"search_amazon_products","request":{"keyword":"<用户关键词>"}}
```

```json
{"command":"get_amazon_product_detail","request":{"asin":"<用户提供或真实返回的 ASIN>"}}
```

```json
{"command":"get_amazon_category_products","request":{"categoryId":"<真实类目 ID>"}}
```

```json
{"command":"get_amazon_best_sellers","request":{"category":"<顶级类目标识，例如 electronics>"}}
```

```json
{"command":"get_amazon_top_reviews","request":{"asin":"<用户提供或真实返回的 ASIN>"}}
```

## 参数与字段流规则

- `asin` 必须来自用户提供的 ASIN 或本次真实返回中明确标注的 ASIN；不从标题、链接片段或猜测中拼接。
- `categoryId` 和 `category` 属于不同命令的输入，不自行互转。
- 已知可用示例：`categoryId=12097478011` 与 `country=US` 可用于耳机相关类目商品查询；该 ID 不是通用默认值。
- 如果用户没有提供有效 `categoryId`，且当前结果没有可靠来源可提供该 ID，应说明需要有效类目 ID并停止，不猜测数字、从名称拼接或把其他 ID 当作可用值。
- 如果商品结果实际返回 `sales_volume` 等购买提示字段，只按原字段和原值展示，标明这是本次 MCP 返回字段；不能将其解释为准确销量、销售额或卖家后台销售数据。
- `country` 只有在用户明确站点且当前工具资料确认该代码时传入；不把站点域名直接当作国家代码。
- `sortBy`、`productCondition`、`dealsAndDiscounts` 只按上方枚举和当前工具 Schema 使用，不主动试错。
- 上述三个参数只在用户明确提出对应筛选/排序时传入，并且必须使用上述大写枚举；不把中文描述或自行猜测的值传给 MCP。`isPrime` 的枚举仍未确认，无依据时省略。
- `page` 只在用户需要分页且命令支持时传入；不自动遍历。
- `timeout` 不自行设定数值；除非宿主/用户已明确要求，否则省略。

### `get_amazon_best_sellers` 的类目限制

- 当前命令按 Schema 使用 `category` 类目标识；`electronics` 已完成真实调用并成功返回。
- 已验证失败案例：自然语言叶子类目 `Wireless Earbuds`、类目节点 ID 和 `home` 曾返回 HTTP 400「解析失败」。这些案例不代表所有非顶级输入都必然失败，也不证明所有其他顶级类目标识都支持。
- 其他顶级类目标识的可用性取决于当前工具和站点；不承诺所有类目均支持，也不据一次失败推断全局不支持。
- 不把叶子类目或节点 ID 自动转换成顶级标识；输入来源不清时先说明验证范围，不盲目重试类目变体。

### 搜索空结果与站点/页深

`search_amazon_products` 在部分站点或较深页码可能返回 `success=true` 但 `products` 为空。这表示本次站点与页深组合没有可展示结果，不等同于 MCP 连接失败；应报告空结果并停止，不要因此重复授权或改用未经请求的其他命令。

## 商品与榜单结果的保守解析

- 搜索结果和详情结果可能出现标题后缀差异；以 ASIN 识别同一商品，分别保留搜索和详情返回的原始标题。
- 标题中的省略号表示返回内容被截断；不自行补全标题。
- `product_price`、`currency` 等字段为 `null` 时标注“未返回”，不解释为 0、免费或无货。
- 截断的 `product_badge` 不自行补全或改写。
- 畅销榜可能包含订阅服务等非实物商品；用户要求实体商品时标注或排除，并保留真实榜单顺序，不伪造补位排名。
- 畅销榜返回 50 条但没有 `total_products` 时，只报告本页实际返回 50 条，不推断榜单总量。
- 类目商品返回可能覆盖比用户预期更宽的细分类目；按实际商品信息核对，不把返回结果自动当作单一叶子类目。

## Amazon 评论：已确认字段和样本处理

现有 Amazon 评论分析 skill 记录了 `get_amazon_top_reviews` 的这些字段：

| 展示内容 | 字段 |
|---|---|
| 商品与站点 | `data.asin`, `data.country` |
| 评论列表与去重 | `data.reviews[]`, `review_id` |
| 星级、标题、正文 | `review_star_rating`, `review_title`, `review_comment` |
| 日期与有用票 | `review_date_iso`, `review_date`, `helpful_votes`（可能为 `null`） |
| 验证购买与 Vine | `is_verified_purchase`, `is_vine` |
| 图片与视频 | `review_images`, `review_video` |
| 实际商品与变体 | `product_title`, `reviewed_product_asin`, `reviewed_product_url`, `is_different_asin`, `reviewed_product_variant` |
| 评论入口 | `review_link` |
| 整体评分分布 | `data.rating_distribution` |

处理规则：

- 按实际 `review_id` 去重；没有 ID 时不凭标题猜测重复关系；
- 星级、关键词、验证购买、Vine、媒体筛选只在已返回样本内完成；
- `rating_distribution` 与评论样本分开呈现；
- 评论列表为空但评分分布存在时，分别报告两种事实；
- 本次热门评论响应验证为 10 条；当前没有已确认的分页能力，不承诺全量历史评论；
- 必须逐条结合 `reviewed_product_asin` 与 `is_different_asin` 判断评论归属；`is_different_asin=true` 的评论不得计入目标 ASIN 的口碑汇总，应单独标注为其他变体样本；
- `helpful_votes=null` 按“本次未返回”处理，不按 0 统计；
- 缺失字段保留“未返回”，不默认为 0 或空值。

## 详情结果中的评论字段

`get_amazon_product_detail` 的真实返回可能已经包含 `top_reviews`、`top_reviews_global`、`rating_distribution`、`review_aspects` 等评论相关字段。用户未额外要求独立评论抓取时，优先使用详情响应中实际返回的字段，不重复调用 `get_amazon_top_reviews`；仅当用户明确要求独立评论样本，或详情响应未提供所需字段时，才调用独立评论命令。

## 商品命令返回边界

当前版本没有把商品搜索、商品详情、类目商品和畅销榜的未知返回字段写死。调用后：

1. 优先读取本次 `structuredContent`；没有时读取本次文本 JSON；
2. 只解释实际存在且能明确识别的字段；
3. 不猜测标题、价格、评分、库存、图片、变体或链接字段名；
4. 不能因为字段缺失就改调其他命令；只有用户明确要求且另一个命令确实匹配时才继续。

## 结果判定

先检查 MCP 层 `isError`。若业务返回包含 `success` 和 `code`，按本次实际响应核对；现有评论参考要求成功时检查 `success=true` 且 `code=200`。不要把旧评论接口的成功结构未经核实地套到其他 Amazon 子命令。
