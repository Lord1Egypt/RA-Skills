# 1688 MCP 工具与参数

调用前从当前客户端真实工具列表发现操作名为 `collect_commerce` 的工具并读取 Schema。使用当前实际暴露的完整工具名，调用结构为：

```json
{"command":"<1688 command>","request":{}}
```

## command 与字段

以下命令和字段来自当前工具定义。字段名不得改写，也不得增加 `url`、`link`、`id` 等近义字段。

| command | 必填字段 | 允许字段 |
|---|---|---|
| `get_ali1688_categories_detail` | 无 | `catId`, `timeout`, `paginationContext` |
| `get_ali1688_categories_items` | `catId` | `catId`, `language`, `page`, `pageSize`, `sort`, `priceStart`, `priceEnd`, `newArrival`, `supportDropshipping`, `freeShipping`, `isSuperFactory`, `timeout`, `paginationContext` |
| `get_ali1688_details_item-by-url` | `url` | `url`, `scene`, `optimizeTitle`, `language`, `timeout`, `paginationContext` |
| `get_ali1688_images_convert` | 无 | `url`, `imgBase64`, `searchApiEndpoint`, `timeout`, `paginationContext` |
| `get_ali1688_item_detail` | `itemId` | `itemId`, `scene`, `optimizeTitle`, `language`, `timeout`, `paginationContext` |
| `get_ali1688_items_images` | `itemId` | `itemId`, `timeout`, `paginationContext` |
| `get_ali1688_items_reviews` | `itemId` | `itemId`, `page`, `sortType`, `timeout`, `paginationContext` |
| `get_ali1688_items_shipping` | `itemId`, `province` | `itemId`, `province`, `totalQuantity`, `totalWeight`, `timeout`, `paginationContext` |
| `get_ali1688_shops_categories` | 无 | `shopUrl`, `memberId`, `timeout`, `paginationContext` |
| `get_ali1688_shops_items` | `memberId` | `memberId`, `page`, `pageSize`, `sort`, `shopCatId`, `priceStart`, `priceEnd`, `timeout`, `paginationContext` |
| `get_ali1688_shops_items-by-url` | `shopUrl` | `shopUrl`, `page`, `pageSize`, `sort`, `cat`, `catType`, `timeout`, `paginationContext` |
| `get_ali1688_shops_profile` | 无 | `shopUrl`, `memberId`, `timeout`, `paginationContext` |
| `search_ali1688_cross-border` | 无 | `keyword`, `catId`, `page`, `pageSize`, `language`, `sort`, `priceStart`, `priceEnd`, `newArrival`, `supportDropshipping`, `freeShipping`, `isSuperFactory`, `timeout`, `paginationContext` |
| `search_ali1688_cross-border-image` | `imgUrl` | `imgUrl`, `language`, `page`, `pageSize`, `sort`, `priceStart`, `priceEnd`, `supportDropshipping`, `isFactory`, `verifiedSupplier`, `freeShipping`, `newArrival`, `timeout`, `paginationContext` |
| `search_ali1688_factories` | `keyword` | `keyword`, `page`, `pageSize`, `sort`, `timeout`, `paginationContext` |
| `search_ali1688_image` | `imgUrl` | `imgUrl`, `page`, `pageSize`, `sort`, `moq`, `priceStart`, `priceEnd`, `supportDropshipping`, `isFactory`, `verifiedSupplier`, `freeShipping`, `newArrival`, `timeout`, `paginationContext` |
| `search_ali1688_items` | `keyword` | `keyword`, `page`, `pageSize`, `sort`, `moq`, `priceStart`, `priceEnd`, `newArrival`, `supportDropshipping`, `freeShipping`, `isSuperFactory`, `timeout`, `paginationContext` |

## 发布状态与证据状态

以下两个 command 保留在 Schema、Atomic Index 和未来可恢复的 Recipe 中，但当前不得由 Skill 路由：

- `get_ali1688_images_convert`：已有解析错误证据；
- `search_ali1688_cross-border-image`：已有解析错误证据。

另外，`search_ali1688_items` 不接受已测试的 `language`；工厂 `pageSize=5` 曾返回 20 条；物流 `province` 曾被忽略并返回默认目的地/0 费用。这些是当前测试观察，不应扩展成平台永久限制。

- 已确认：17 个 command 的名称、必填字段和允许字段来自当前 `collect_commerce` 工具定义。
- 尚未确认：这些字段的具体类型、默认值、枚举完整集合、返回 JSON 结构和 JSON Path。
- 因此文档只固定字段名和 required/allowed 关系；不会把 `page`、`pageSize`、ID 或筛选字段的类型写成未经 Schema 下发的结论。

## 最小验证方法

1. 用一个用户提供的关键词测试 `search_ali1688_items`，记录真实返回的商品标识和字段路径；
2. 用该响应明确返回的 `itemId` 测一次 `get_ali1688_item_detail`，再按用户要求分别测评价、图片或物流；物流必须另有真实 `province`；
3. 用一个可访问图片地址测试 `search_ali1688_image`，用一个工厂关键词测试 `search_ali1688_factories`；
4. 用用户提供的 `shopUrl` 或 `memberId` 测店铺资料，再按用户要求接店内商品或类目；
5. 只在用户提供或真实响应给出 `catId` 时测试类目商品，不把名称转换成 ID。

上述调用应逐项记录真实响应后再补 JSON Path；在没有对应真实响应前，不补写未经证实的 JSON Path。

## 参数来源与字段处理

- `itemId`、`memberId`、`catId`、URL 和图片地址必须来自用户或本次真实返回；
- 用户未提出筛选时省略筛选字段，不自行设置价格、起订量或排序默认值；
- `paginationContext` 只按工具返回原样传递；
- 只解释实际存在的返回字段，不能把搜索候选或店铺标签解释为已验证工厂资质；
- `get_ali1688_images_convert` 和 `search_ali1688_cross-border-image` 当前不调用；后端修复后必须分别取得新的真实成功样本，再恢复对应路由。
- `search_ali1688_items` 不传已被拒绝的 `language`；`pageSize` 只表达请求意图，按实际返回数量交付。
- 物流结果必须核对返回的实际目的地；若目的地回落为默认值或费用为 0，不按传入的 `province` 宣称形成指定省份报价。
- 搜索和详情价格保留原字段口径；若同时出现展示价、区间价、起批价或 `moq`，分别标注来源，不直接横向比较。
