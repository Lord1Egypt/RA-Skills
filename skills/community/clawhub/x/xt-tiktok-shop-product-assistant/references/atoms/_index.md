# Atomic Index / TikTok Shop 原子命令索引

本索引记录 XT `collect_commerce` 的 TikTok Shop 商品 command，不把 TikTok 内容、达人或直播 command 当作商品 command。

| atom_id / command | MCP 工具 | 业务领域 | 输入条件 | risk | 幂等性 | 链路角色 | Schema 来源 |
|---|---|---|---|---|---|---|---|
| `search_tiktok_shop_products` | `collect_commerce` | 商品搜索 | 用户提供关键词，字段按实时 Schema | Schema 未声明 | Schema 未声明 | starter | 当前工具 Schema |
| `get_tiktok_shop_product_detail` | `collect_commerce` | 商品详情 | 用户或真实响应提供有效商品标识 | Schema 未声明 | Schema 未声明 | terminal | 当前工具 Schema |

当前 Schema 未展开 request 字段和返回字段；调用前必须读取实时 Schema，不得用 TikTok 内容、达人或直播参数替代。
