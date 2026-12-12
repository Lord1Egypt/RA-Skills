# TikTok Shop MCP 工具与参数

调用前从当前客户端真实工具列表发现操作名为 `collect_commerce` 的工具并读取 Schema。命令名和调用结构如下：

```json
{"command":"<TikTok Shop command>","request":{}}
```

## command 索引

| command | 能力 |
|---|---|
| `search_tiktok_shop_products` | TikTok Shop 关键词商品搜索 |
| `get_tiktok_shop_product_detail` | TikTok Shop 商品详情 |

## command 状态与证据状态

| command / 能力 | 当前状态 | 是否进入普通用户路由 |
|---|---|---|
| `search_tiktok_shop_products` | 可用：已有真实商品搜索结果，可整理业务字段 | 是，仅执行关键词搜索和搜索级整理 |
| `get_tiktok_shop_product_detail` | 不可用：曾出现内层地区不匹配业务错误，外层成功状态不可信 | 否 |
| 详情级比较 | 不可用：依赖详情字段 | 否；保留完整 Recipe 供恢复后复测 |
| 未取得有效结果或调用条件不完整的其他变体 | 待验证 | 否 |

单次偶发返回不自动解除状态；必须同时有有效商品业务字段、明确地区语义和可重复的调用条件，才可恢复详情路由。

- 已确认：当前 `collect_commerce` command 枚举包含 `search_tiktok_shop_products` 和 `get_tiktok_shop_product_detail`。
- 已确认的 request 形状：搜索必填 `keyword`，可选 `region`、`offset`、`pageToken`、`timeout`、`paginationContext`；详情必填 `productId`，可选 `region`、`timeout`、`paginationContext`。字段类型和地区语义仍需成功样本确认。
- 已观察到详情请求使用 `productId`，响应内曾出现 `error_code=100000`，含义为商品与代理地区不匹配；外层 `success=true` 不代表详情业务成功。
- 搜索结果可能包含 `product_marketing_info.placement_labels_ui` 等前端渲染配置，含样式字符串、`theme()` 模板和 `visibilityScript`，这些不是商品业务字段。
- 页面配置、推荐位和内层错误不得作为商品详情输出；不把 `keyword`、`productId`、`itemId` 或未在 Schema 中出现的字段互换。

### 详情成功判定

必须同时满足：工具层无错误；响应内没有非零业务 `error_code`；返回商品业务字段（如标题、价格或商品 ID）；地区/代理地区语义明确。任一条件不满足，详情即失败，不盲重试、不换 ID。

## 最小验证方法

1. 在目标客户端读取两个 command 的完整 request Schema；
2. 选择一个用户关键词，只用 Schema 明确的必填字段调用一次搜索；
3. 记录响应中明确的商品标识字段和路径；
4. 用该原值调用一次详情；
5. 若搜索没有返回可接力标识，停止并只交付搜索结果，不试猜详情参数。

搜索已出现可交付结果，但详情业务字段尚不可用；在详情响应恢复商品字段前，不得声称详情或搜索→详情闭环可用。

## 参数与字段流

- 关键词、商品标识和站点只来自用户或当前工具 Schema；
- 详情查询只使用用户提供或搜索结果中明确返回的商品标识；
- 不从标题、链接片段、数组位置或自然语言猜测 ID；
- 只解释实际返回字段，缺失字段写“本次未返回”；
- 对 `placement_labels_ui`、样式、`theme()`、`visibilityScript`、`components_map` 和 `global_fe_config` 等页面渲染/推荐配置，不作为商品业务信息输出；
- 未出现于实时 Schema 的字段不传入，不通过连续变更字段试错。
