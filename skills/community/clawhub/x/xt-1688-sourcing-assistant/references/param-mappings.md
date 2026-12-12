# Param & Field Mapping Index / 1688 参数与字段映射

## 使用原则

1. 1688 命令的字段名和允许字段以 `references/mcp-tools.md` 的当前 Schema 摘要为准。
2. 用户提供的起点字段可直接进入对应命令；下游 ID 必须来自用户或上游真实响应中明确标出的字段。
3. 当前工具定义没有提供字段类型、返回 JSON 结构或 1688 JSON Path，因此不写死 `$.data...` 路径。
4. 只有在响应明确标出标识时，才建立跨命令接力；否则保留当前结果并停止。

## 字段流字典

| 上游 | 明确输出 | 下游 | 下游输入 | 证据等级 |
|---|---|---|---|---|
| `search_ali1688_items` | 真实返回的商品 ID | `get_ali1688_item_detail` / reviews / shipping / images | `itemId` | 输入字段名已确认；响应路径待真实验证 |
| `search_ali1688_image` / 跨境图片搜索 | 真实返回的商品 ID | 商品详情链 | `itemId` | 输入字段名已确认；响应路径待真实验证 |
| `search_ali1688_factories` | 真实返回的店铺/会员标识 | 店铺资料或店内商品 | `memberId` 或 `shopUrl` | 输入字段名已确认；响应路径待真实验证 |
| 店铺资料/店铺类目 | 真实返回的 `memberId`、`shopUrl` 或 `shopCatId` | 店内商品/类目商品 | 对应 Schema 字段 | 输入字段名已确认；响应路径待真实验证 |
| 类目详情 | 真实返回的 `catId` | `get_ali1688_categories_items` | `catId` | 输入字段名已确认；响应路径待真实验证 |

## 用户直接输入

- `itemId`：可直接进入商品详情；
- 商品 `url`：可直接进入 URL 详情；
- `memberId` 或 `shopUrl`：可直接进入店铺资料或店内商品；
- `catId`：可直接进入类目详情或类目商品；
- `province`：只有用户需要物流时才传入；
- `imgUrl`：可进入图片找货命令。

## 禁止映射

- 不把商品 ID、店铺会员 ID、店铺类目 ID和商品类目 ID互换；
- 不从商品名称、店铺名称、图片或 URL 片段猜 ID；
- 不把搜索结果自动接力到详情、评价、物流和店铺查询；
- 不使用未出现在当前 Schema 的同义字段。
