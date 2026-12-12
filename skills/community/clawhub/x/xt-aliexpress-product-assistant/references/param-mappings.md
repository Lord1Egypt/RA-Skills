# Param & Field Mapping Index / AliExpress 参数与字段映射

## 使用原则

- 当前已观察到搜索使用 `keyword`，详情使用 `itemId`；`page` 按已观察校验作为 string 传入；其余 required 关系以实时 Schema 为准；
- 搜索结果只有明确返回商品标识时，才能接力到 `get_aliexpress_product_detail`；
- 当前环境未提供 AliExpress 返回 JSON Path，因此不写死路径；
- 用户直接提供有效商品标识时，可直接进入详情，不先搜索；
- 不从标题、链接片段、数组位置或自然语言猜测商品 ID。

| 上游 | 输出 | 下游 | 输入 | 证据等级 |
|---|---|---|---|---|
| `search_aliexpress_products` | `resultList[].item.itemId` | `get_aliexpress_product_detail` | `itemId` | 已有真实成功调用支持；详情字段随响应变化 |

| `search_aliexpress_products` | `resultList[].item.averageStarRate`、`sales`、`sku.def.promotionPrice`、`itemUrl` | 用户输出或搜索级比较 | 对应搜索字段 | 搜索响应确认；不能冒充详情字段 |

| `get_aliexpress_product_detail` | `title`、`description`、`product_id`、`site`、`images`、`paginationContext`（如实际返回） | 详情输出 | 原字段展示 | 详情响应确认；不代表每次都返回 |

## 不允许的映射

不把 Amazon 的 `asin`、1688 的 `itemId` 或其他平台 ID 字段直接传给 AliExpress 详情命令。
