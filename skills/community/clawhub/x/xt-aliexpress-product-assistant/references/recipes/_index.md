# Recipe Index / 编排索引

## 匹配规则

1. 先理解用户完整目标、商品对象和交付形式。
2. 单一目标选择最小 Recipe；组合任务按真实依赖顺序串联。
3. 当前普通用户路由只开放 `search_products`；详情和比较 Recipe 仅保留给后端修复后的复测，不进入普通路由。
4. 只有缺少影响实际调用的必要字段，或不同解释会导致不同 command/参数时才询问。
5. 命中后只读取 `references/recipes/aliexpress.md` 对应段落，再读取工具与参数说明。

| recipe_id | display_name | trigger_keywords | steps | est_calls | file |
|---|---|---|---:|---:|---|
| `search_products` | 关键词商品搜索 | 搜索速卖通、AliExpress、找商品、关键词找品、商品列表、商品标题、商品链接、商品ID、促销价、价格、评分、销量字段、排序、分页、海外选品 | 1 | 1 | `recipes/aliexpress.md` |
| `product_detail` | 单商品详情（暂不开放） | 后端修复后复测 | — | — | `recipes/aliexpress.md` |
| `product_compare` | 多商品基础比较（暂不开放） | 后端修复后复测 | — | — | `recipes/aliexpress.md` |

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
- 不扩展到订单、广告、卖家后台或评论等未列命令。
