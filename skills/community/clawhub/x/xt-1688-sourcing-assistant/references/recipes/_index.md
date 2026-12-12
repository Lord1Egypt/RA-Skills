# Recipe Index / 编排索引

## 匹配规则

1. 先理解用户完整目标、对象和交付结果。
2. 单一目标选择最小 Recipe；用户明确组合任务时按依赖顺序串联。
3. 用户提供有效 ID、URL 或图片地址并要求详情时直接进入对应 Recipe，不先重复搜索。
4. 只有缺少影响调用的必要输入，或不同解释会导致不同 command/参数时才询问。
5. 命中后只读取 `references/recipes/1688.md` 对应段落，再读取对应的工具与参数说明。

| recipe_id | display_name | trigger_keywords | steps | est_calls | file |
|---|---|---|---:|---:|---|
| `keyword_sourcing` | 关键词找货 | 搜货、找货、搜商品、同款 | 1 | 1 | `recipes/1688.md` |
| `image_sourcing` | 以图找货 | 以图找货、图片找同款 | 1 | 1 | `recipes/1688.md` |
| `cross_border_sourcing` | 跨境货源筛选 | 跨境货源、代发、包邮、工厂筛选 | 1 | 1 | `recipes/1688.md` |
| `item_detail` | 商品详情 | 查商品详情、打开商品 | 1 | 1 | `recipes/1688.md` |
| `item_reviews` | 商品评价（需单独验证） | 查商品评价、商品评论 | — | — | `recipes/1688.md` |
| `item_images` | 商品图片（需单独验证） | 查商品图片、商品主图 | — | — | `recipes/1688.md` |
| `item_shipping` | 商品物流（需单独验证） | 查物流、运费、配送 | — | — | `recipes/1688.md` |
| `image_input_prepare` | 图片输入转换（需单独验证） | 图片转换、图片格式处理 | — | — | `recipes/1688.md` |
| `shop_supplier_research` | 店铺与供应商研究 | 查店铺、店内商品、店铺类目 | 1–3 | 1–3 | `recipes/1688.md` |
| `factory_research` | 工厂研究 | 找工厂、供应商初筛 | 1 | 1 | `recipes/1688.md` |
| `category_sourcing` | 类目货源研究 | 查类目、类目商品 | 1–2 | 1–2 | `recipes/1688.md` |

## Recipe 串联

| 已完成 Recipe | 可接下游 | 接力条件 |
|---|---|---|
| `keyword_sourcing` / `image_sourcing` | `item_detail` | 结果明确返回 `itemId` 且用户要求详情 |
| `factory_research` | `shop_supplier_research` | 结果明确返回 `memberId` 或 `shopUrl` 且用户要求店铺研究 |
| `category_sourcing` | `keyword_sourcing` | 用户明确要求从类目转为关键词找货 |

不因关键词同时命中多个 Recipe 就串联；只按用户完整目标和真实依赖接力。

## 不默认调用

- 搜索后不自动补详情、评价、物流或店铺研究；
- 图片找货后不自动转换图片或补跨境筛选；
- 不自动遍历分页；
- 不把 17 个命令全部串成一份报告。
- `item_reviews`、`item_images`、`item_shipping` 需取得对应成功样本后再进入普通路由；
- 图片输入转换和跨境图片找货需取得对应成功样本后再进入普通路由；Recipe 保留用于后续验证。
