# AliExpress Recipe 详情

本文件按需读取。调用前必须读取实时工具 Schema。搜索字段和 `itemId` 接力已有真实响应依据；详情字段随响应变化，未返回字段不补猜。搜索没有经过验证的站点/国家筛选参数。

## Recipe: `search_products` · 关键词商品搜索

> 触发：搜索速卖通、找商品、整理商品列表。预计调用：1 次。

### Inputs

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `keyword` | string | 是 | 用户商品关键词 |
| `page` | string | 否 | 按已观察校验作为字符串传入 |
| 其他筛选 | 按实时 Schema | 否 | 当前不承诺 site/country 筛选；仅传 Schema 明确支持的字段 |

### Atomic Steps

| step | atom | in_map | extract | on_err |
|---|---|---|---|---|
| 1 | `search_aliexpress_products` | 关键词 → `keyword`；页码按 string → `page` | 从 `resultList[].item.itemId` 提取详情接力标识；保留搜索标题、评分、销量、促销价和链接为搜索字段 | 返回错误或空结果并停止 |

### Output

整理实际返回的商品列表；价格、评分、链接等字段仍以本次响应为准，未返回字段写“本次未返回”。默认结果不标记为特定国家/站点市场结果。

只有响应明确给出可用于详情请求的商品标识时，才允许把该原值传给 `product_detail`；没有标识时只交付搜索结果。

### Fallback

如果实时 Schema 没有显示可用关键词字段，说明当前工具定义不足并停止，不猜测 `keyword` 或其他字段名。

### 停止条件

一页结果、空结果或错误后停止；不自动进入详情。

## Recipe: `product_detail` · 单商品详情

> 触发：查商品详情、打开商品。预计调用：1 次。

### Inputs

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `itemId` | string/按实时 Schema | 是 | 真实商品标识；来源为用户或搜索响应明确返回的 `resultList[].item.itemId` |

### Preconditions

商品标识必须由用户提供，或来自搜索响应中明确标出的详情标识；详情 request 使用 `itemId`，不把详情响应的 `product_id` 反向当作请求字段。

### Atomic Steps

| step | atom | in_map | extract | on_err |
|---|---|---|---|---|
| 1 | `get_aliexpress_product_detail` | 用户商品标识 → `itemId`；可选 `site` 仅按 Schema 原值传入 | 读取本次实际详情字段，包括可能出现的 `title`、`description`、`product_id`、`site`、`images`、`paginationContext`；不把可能缺失写成永久限制 | 返回错误并停止 |

### Output

只展示本次实际返回的商品详情。已确认字段可包含 `title`、`description`、`product_id`、`site`、`images` 和 `paginationContext`，但不保证每次返回；价格、评分、销量、库存、卖家、SKU 等若本次未返回则标注“本次未返回”，不得用搜索字段冒充详情字段。

### Fallback

详情失败时不自动改成搜索、换 ID 或连续试探；若用户允许，可另行执行关键词搜索。

### 停止条件

详情返回或错误后停止。

## Recipe: `product_compare` · 多商品基础比较

> 触发：比较商品、竞品对比。预计调用：按用户指定数量调用。

### Inputs

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| 商品标识列表 | 以实时 Schema 为准 | 是 | 至少两个；成员类型和详情字段由 Schema 确认，来源为用户或真实搜索结果 |
| 比较维度 | 以实时 Schema 和实际响应为准 | 否 | 只比较共同实际返回字段 |

### Atomic Steps

| step | atom | in_map | extract | on_err |
|---|---|---|---|---|
| 1..N | `get_aliexpress_product_detail` | 每个商品标识 → 实时 Schema 对应字段 | 读取每个响应的实际字段；不写死 JSON Path | 保留成功对象，单独标记失败对象 |

### Output

先并列展示事实，再比较共同返回字段。若本次详情字段较少，则只做本次共同返回字段的对照；不把单次字段缺失解释为平台永久限制，不推导价格、评分、销量、卖家或库存差异，也不使用一个商品的字段填补另一个商品。

### Fallback

部分详情失败时交付其余成功结果并说明缺失对象；不自动扩大商品数量。

### 停止条件

用户指定商品全部处理、额度/权限/限流错误或结果无法可靠映射时停止。
