# Amazon 原子命令索引

本索引用于按需定位 Amazon 的原子 MCP command。调用前仍须读取当前客户端暴露的 `collect_commerce` Schema，并以实时 Schema 和响应为准。

| command | 业务领域 | 必填输入 | 链路角色 |
|---|---|---|---|
| `search_amazon_products` | 关键词商品搜索 | `keyword` | 搜索入口；可向详情传递真实返回的 ASIN |
| `get_amazon_product_detail` | ASIN 商品详情 | `asin` | 单 ASIN 详情、搜索后详情、比较 |
| `get_amazon_top_reviews` | 热门评论样本 | `asin` | 独立评论洞察；仅在用户明确要求或详情字段不足时调用 |
| `get_amazon_best_sellers` | 类目畅销榜 | `category` | 榜单研究入口 |
| `get_amazon_category_products` | 类目商品 | `categoryId` | 精确类目查询入口 |

这些 command 都通过同一个 `collect_commerce` 工具调用，不把 command 名称拼成独立工具名；不使用未被当前 Schema 声明的参数。
