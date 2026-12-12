# Atomic Index / 1688 原子命令索引

本索引记录 XT `collect_commerce` 的 1688 子命令。工具名称由当前客户端动态发现；Schema 来源为当前会话中实际暴露的 `collect_commerce` 工具声明。

| atom_id / command | MCP 工具 | 业务领域 | 输入条件 | risk | 幂等性 | 链路角色 | Schema 来源 |
|---|---|---|---|---|---|---|---|
| `search_ali1688_items` | `collect_commerce` | 商品搜索 | keyword | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `search_ali1688_image` | `collect_commerce` | 图片找货 | imgUrl | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `search_ali1688_cross-border` | `collect_commerce` | 跨境找货 | 用户目标；无固定必填字段 | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `search_ali1688_cross-border-image` | `collect_commerce` | 跨境图片找货 | imgUrl | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `search_ali1688_factories` | `collect_commerce` | 工厂研究 | keyword | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `get_ali1688_item_detail` | `collect_commerce` | 商品详情 | itemId | Schema 未声明 | Schema 未声明 | terminal | 当前工具 Schema |
| `get_ali1688_details_item-by-url` | `collect_commerce` | URL 商品详情 | url | Schema 未声明 | Schema 未声明 | terminal | 当前工具 Schema |
| `get_ali1688_items_reviews` | `collect_commerce` | 商品评价 | itemId | Schema 未声明 | Schema 未声明 | terminal | 当前工具 Schema |
| `get_ali1688_items_shipping` | `collect_commerce` | 物流估算 | itemId + province | Schema 未声明 | Schema 未声明 | terminal | 当前工具 Schema |
| `get_ali1688_items_images` | `collect_commerce` | 商品图片 | itemId | Schema 未声明 | Schema 未声明 | terminal | 当前工具 Schema |
| `get_ali1688_images_convert` | `collect_commerce` | 图片输入转换 | 用户提供 URL 或 Base64 | Schema 未声明 | Schema 未声明 | standalone | 当前工具 Schema |
| `get_ali1688_shops_profile` | `collect_commerce` | 店铺资料 | shopUrl 或 memberId | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `get_ali1688_shops_items` | `collect_commerce` | 店内商品 | memberId | Schema 未声明 | Schema 未声明 | relay | 当前工具 Schema |
| `get_ali1688_shops_items-by-url` | `collect_commerce` | URL 店内商品 | shopUrl | Schema 未声明 | Schema 未声明 | relay | 当前工具 Schema |
| `get_ali1688_shops_categories` | `collect_commerce` | 店铺类目 | shopUrl 或 memberId | Schema 未声明 | Schema 未声明 | relay | 当前工具 Schema |
| `get_ali1688_categories_detail` | `collect_commerce` | 类目详情 | 用户提供或真实返回的 catId | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `get_ali1688_categories_items` | `collect_commerce` | 类目商品 | catId | Schema 未声明 | Schema 未声明 | relay | 当前工具 Schema |

“Schema 未声明”表示工具元数据没有给出风险、幂等性或写入标记；Agent 不得擅自把它解释为低风险或已验证幂等。
