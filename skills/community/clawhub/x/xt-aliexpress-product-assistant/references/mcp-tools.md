# AliExpress MCP 工具与参数

调用前从当前客户端真实工具列表发现操作名为 `collect_commerce` 的工具并读取 Schema。命令名和调用结构如下：

```json
{"command":"<AliExpress command>","request":{}}
```

## command 索引

| command | 能力 |
|---|---|
| `search_aliexpress_products` | AliExpress 关键词商品搜索 |
| `get_aliexpress_product_detail` | AliExpress 商品详情 |

## 证据状态与发布边界

- 已确认：当前 `collect_commerce` command 枚举包含 `search_aliexpress_products` 和 `get_aliexpress_product_detail`。
- 已确认的 request 形状：搜索必填 `keyword`，可选 `page`、`sort`、`timeout`、`paginationContext`；已观察到 `page` 按 string 传入。详情必填 `itemId`，可选 `site`、`timeout`、`paginationContext`。
- 已观察到的搜索字段路径：`resultList[].item.itemId`、`title`、`averageStarRate`、`sales`、`sku.def.promotionPrice`、`itemUrl`。
- 已观察到详情响应可包含 `title`、`description`、`product_id`、`site`、`images` 和 `paginationContext`；字段集合可能随商品和响应变化，`images` 也可能为空。不得把这组观察永久写成详情能力上限。
- 详情中未返回的价格、评分、销量、卖家、库存或 SKU 需标记为“本次未返回”，不能从搜索字段冒充详情字段。
- 搜索没有可验证的 `site`/`country` 筛选参数；不要把默认结果描述为特定国家/站点市场结果。

### 已确认字段接力

`resultList[].item.itemId` → `get_aliexpress_product_detail.request.itemId` 为已成功调用验证的映射；详情返回的 `product_id` 是响应字段，不反向替代请求字段。

不能把 `keyword`、`productId`、`itemId` 或任何未在当前 Schema/响应中出现的字段扩展成结论。

## 最小验证方法

1. 在目标客户端读取两个 command 的完整 request Schema；
2. 选择一个用户关键词，只用 Schema 明确的必填字段调用一次搜索；
3. 记录响应中明确的商品标识字段和路径；
4. 用该原值调用一次详情；
5. 若搜索没有返回可接力标识，停止并只交付搜索结果，不试猜详情参数。

搜索和一次详情调用已有运行记录；详情字段按本次响应变化，不能把搜索结果中的商品列表扩展解释为完整详情，也不能承诺价格、评分或卖家字段一定返回。

## 参数与字段流

- 关键词、商品标识和站点只来自用户或当前工具 Schema；
- 详情查询只使用用户提供或搜索结果中明确返回的商品标识；
- 不从标题、链接片段、数组位置或自然语言猜测 ID；
- 只解释实际返回字段，缺失字段写“本次未返回”；
- 未出现于实时 Schema 的字段不传入，不通过连续变更字段试错。
