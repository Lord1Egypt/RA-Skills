# Param & Field Mapping Index / TikTok Shop 参数与字段映射

## 使用原则

- 已确认搜索使用 `keyword`，可选 `region`、`offset`、`pageToken`；详情使用 `productId`，可选 `region`。字段类型和地区语义仍以实时 Schema 与成功样本为准；
- 搜索结果只有明确返回商品标识时，才能接力到 `get_tiktok_shop_product_detail`；
- 当前环境未提供 TikTok Shop 返回 JSON Path，因此不写死路径；
- 用户直接提供有效商品标识时，可直接进入详情，不先搜索；
- 不从标题、链接片段、数组位置或自然语言猜测商品 ID。

| 上游 | 输出 | 下游 | 输入 | 证据等级 |
|---|---|---|---|---|
| `search_tiktok_shop_products` | 实时响应明确的商品标识 | `get_tiktok_shop_product_detail` | 实时 Schema 明确的详情标识字段 | 业务关系已确认；字段名、类型和 JSON Path 待验证 |

## 不允许的映射

不把 TikTok 视频的 `postId`、达人 ID、直播字段或其他平台商品 ID直接传给 TikTok Shop 商品详情命令。
