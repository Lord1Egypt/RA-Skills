# Recipe Index / 编排索引

## 匹配规则

1. 先理解用户完整目标、商品对象和交付形式。
2. 单一目标选择最小 Recipe；组合任务按真实依赖顺序串联。
3. 用户提供有效商品标识并要求详情时先检查详情门禁；当前门禁阻塞，不调用详情，但保留完整详情 Recipe 供恢复后执行。
4. 只有缺少影响实际调用的必要字段，或不同解释会导致不同 command/参数时才询问。
5. 命中后只读取 `references/recipes/tiktok-shop.md` 对应段落，再读取工具与参数说明。

| recipe_id | display_name | trigger_keywords | steps | est_calls | file |
|---|---|---|---:|---:|---|
| `search_products` | 关键词商品搜索 | 搜索 TikTok Shop、TikTok电商、找商品、关键词找品、整理商品列表、商品标题、商品ID、价格、评分、卖家、店铺、销量提示、海外选品 | 1 | 1 | `recipes/tiktok-shop.md` |
| `product_detail` | 单商品详情（暂不开放） | 后端修复后复测 | — | — | `recipes/tiktok-shop.md` |
| `product_compare` | 多商品基础比较（暂不开放） | 后端修复后复测 | — | — | `recipes/tiktok-shop.md` |

## Recipe 串联

| 已完成 Recipe | 可接下游 | 接力条件 |
|---|---|---|
| `search_products` | — | 当前不自动接详情；详情恢复后再更新 |

不因“商品”一个词自动串联搜索和详情；用户直接给出有效标识时跳过搜索。

## 不默认调用

- 只要搜索时不补详情；
- 有商品标识时不先搜索；
- 不自动翻页、不自动扩大商品数量；
- MCP 失败后仅对适合公开网页检索的普通资料任务执行网络降级，不能用公开网页结果冒充精确商品详情；
- 不扩展到视频、达人、直播、广告或店铺后台等未列命令。
- 详情门禁解除前，不执行 `get_tiktok_shop_product_detail`，也不执行依赖详情字段的比较；搜索级结果仍可按搜索结果中的共同字段整理。
