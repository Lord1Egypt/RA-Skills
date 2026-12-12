# Recipe Index / 编排索引

## 匹配规则

1. 先读完整用户目标，识别主要交付物和明确提出的后续动作。
2. 对单一目标选择能完成任务的最小 Recipe；最长、最具体的触发词只用于解决真正的任务优先级，不机械触发消歧。
3. 用户明确提出组合任务时，按实际依赖串联对应 Recipe，不额外增加展示性调用。
4. 只有缺少影响实际调用的必要参数，或存在会改变命令/参数的实质歧义时才询问；其他情况下直接采用最小安全解释。
5. 命中后只读取 `references/recipes/amazon.md` 对应段落，再读取对应的 MCP 命令说明。

## Recipe 索引

| recipe_id | display_name | trigger_keywords | 主要输入 | 主要命令 | 估计调用 |
|---|---|---|---|---|---:|
| `search_products` | 纯关键词商品搜索 | “搜索 Amazon 商品”“搜商品”“关键词找品”“整理商品列表”“查询商品价格”“查询商品评分”“查 ASIN 列表” | keyword，必要时 country 与筛选 | search | 1 |
| `search_then_detail` | 商品搜索与详情查询 | “搜索后看详情”“搜商品并查看 ASIN 详情”“商品详情查询” | keyword，详情数量，必要时 country | search → detail | 1 + 用户指定详情数 |
| `multi_product_compare` | 多商品对比分析 | “比较多个 ASIN”“ASIN 对比”“竞品商品研究” | 2 个以上 asin，country | detail × N；评论按需 | N，按需增加 |
| `category_products_query` | 类目商品查询 | “查类目商品”“类目选品”“categoryId 查询商品” | categoryId，必要时 country | category_products | 1 页 1 |

## Recipe 接力字段

| 上游 Recipe | 可接下游 | 只允许传递的字段 |
|---|---|---|
| `search_products` | `search_then_detail` / `multi_product_compare` | 搜索结果中明确返回的 ASIN |
| `category_products_query` | `search_then_detail` / `multi_product_compare` | 类目结果中明确返回的 ASIN |

接力时不从标题、链接片段、数组位置或类目名称推断 ASIN；用户未要求下游任务时在当前 Recipe 完成后停止。

## 不默认调用的命令

- 用户只要搜索结果时，不默认补商品详情；
- 用户只要商品详情时，不默认查评论；
- 多商品比较不默认把五个命令全部跑一遍。
