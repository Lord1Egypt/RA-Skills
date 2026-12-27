# 企业页面、产品与客户案例 — 旺小美官网

管理旺小美官网的四类内容资产：企业页面（pages）承载公司介绍等固定页面，产品分类（product-categories）与产品（products）构成产品目录，客户案例（cases）记录客户名称、行业与结果摘要。四组资源均提供创建、列表、详情、更新、删除五个操作，读取状态为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED，写入为小写连字符枚举；所有接口均可用 API Key 调用，分页参数、状态语义与 SEO 字段在四类内容间一致。

## 接口一览
| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 企业页面·创建 | POST | /api/open/v1/pages | pages:write | Key 可调用 |
| 企业页面·列表 | GET | /api/open/v1/pages | pages:read | Key 可调用 |
| 企业页面·详情 | GET | /api/open/v1/pages/{id} | pages:read | Key 可调用 |
| 企业页面·更新 | PUT | /api/open/v1/pages/{id} | pages:write | Key 可调用 |
| 企业页面·删除 | DELETE | /api/open/v1/pages/{id} | pages:write | Key 可调用 |
| 产品分类·创建 | POST | /api/open/v1/product-categories | products:write | Key 可调用 |
| 产品分类·列表 | GET | /api/open/v1/product-categories | products:read | Key 可调用 |
| 产品分类·详情 | GET | /api/open/v1/product-categories/{id} | products:read | Key 可调用 |
| 产品分类·更新 | PUT | /api/open/v1/product-categories/{id} | products:write | Key 可调用 |
| 产品分类·删除 | DELETE | /api/open/v1/product-categories/{id} | products:write | Key 可调用 |
| 产品·创建 | POST | /api/open/v1/products | products:write | Key 可调用 |
| 产品·列表 | GET | /api/open/v1/products | products:read | Key 可调用 |
| 产品·详情 | GET | /api/open/v1/products/{id} | products:read | Key 可调用 |
| 产品·更新 | PUT | /api/open/v1/products/{id} | products:write | Key 可调用 |
| 产品·删除 | DELETE | /api/open/v1/products/{id} | products:write | Key 可调用 |
| 客户案例·创建 | POST | /api/open/v1/cases | cases:write | Key 可调用 |
| 客户案例·列表 | GET | /api/open/v1/cases | cases:read | Key 可调用 |
| 客户案例·详情 | GET | /api/open/v1/cases/{id} | cases:read | Key 可调用 |
| 客户案例·更新 | PUT | /api/open/v1/cases/{id} | cases:write | Key 可调用 |
| 客户案例·删除 | DELETE | /api/open/v1/cases/{id} | cases:write | Key 可调用 |

## POST /api/open/v1/pages · 企业页面·创建

可用性：API Key 可调用（权限 `pages:write`）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| coverUrl | 否 | string | — | 四类内容封面，HTTP(S)图片或旧/media地址，最多2048字符 |
| syncWechat | 否 | boolean | false | 本次保存明确同步到微信；仅公开可见生效，默认false，已有任务拒绝重复排队 |
| title | 是 | string | — | 标题，1至200字符 |
| slug | 是 | string | — | URL标识，字母数字和连字符，最多180字符 |
| contentHtml | 是 | string | — | HTML正文，最多300000字符，服务端清洗 |
| summary | 否 | string | — | 摘要最多500字符；公开时至少20字符 |
| status | 否 | string | "draft" | 保存状态；公开内容改地址会按规则建立301 |
| seoTitle | 否 | string | — | SEO标题，最多200字符，留空采用标题 |
| seoDescription | 否 | string | — | SEO描述，最多320字符，留空采用摘要 |
| sortOrder | 否 | integer | 0 | 排序，范围负100000至100000 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/pages" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>"}'
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## GET /api/open/v1/pages · 企业页面·列表

可用性：API Key 可调用（权限 `pages:read`）

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/pages?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分页对象：`list/total/pageNo/pageSize`；list 条目为内容对象，字段同「企业页面·创建」的响应结构（含 coverUrl、wechatPublication 状态及 canRepublish 等操作标志）。

## GET /api/open/v1/pages/{id} · 企业页面·详情

可用性：API Key 可调用（权限 `pages:read`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/pages/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## PUT /api/open/v1/pages/{id} · 企业页面·更新

可用性：API Key 可调用（权限 `pages:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 参数（Body，application/json）
与「企业页面·创建」相同：coverUrl、syncWechat、title、slug、contentHtml、summary、status、seoTitle、seoDescription、sortOrder，各字段必选性、类型、默认值与语义同上表。

### 请求示例
```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/pages/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>"}'
```

### 响应结构
data 为内容对象，字段同「企业页面·创建」。公开内容改地址会按规则建立 301；syncWechat 仅公开可见生效，已有任务拒绝重复排队。

## DELETE /api/open/v1/pages/{id} · 企业页面·删除

可用性：API Key 可调用（权限 `pages:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/pages/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时 409，保留业务保护。

## POST /api/open/v1/product-categories · 产品分类·创建

可用性：API Key 可调用（权限 `products:write`）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 分类名1至120字符 |
| slug | 是 | string | — | 分类URL标识，最多120字符；后台自动生成紧凑拼音，不加连字符；手动值及已有带连字符地址继续兼容 |
| description | 否 | string | — | 描述，最多320字符 |
| sortOrder | 否 | integer | 0 | 排序 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/product-categories" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","slug":"example-content"}'
```

### 响应结构
data 为分类对象：id/name/slug/description/sortOrder/createdAt/updatedAt；分类列表条目含 `_count.products`。

## GET /api/open/v1/product-categories · 产品分类·列表

可用性：API Key 可调用（权限 `products:read`）

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/product-categories?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分页对象：`list/total/pageNo/pageSize`；list 条目为分类对象 id/name/slug/description/sortOrder/createdAt/updatedAt，含 `_count.products`。

## GET /api/open/v1/product-categories/{id} · 产品分类·详情

可用性：API Key 可调用（权限 `products:read`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/product-categories/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分类对象：id/name/slug/description/sortOrder/createdAt/updatedAt；分类列表条目含 `_count.products`。

## PUT /api/open/v1/product-categories/{id} · 产品分类·更新

可用性：API Key 可调用（权限 `products:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 分类名1至120字符 |
| slug | 是 | string | — | 分类URL标识，最多120字符；后台自动生成紧凑拼音，不加连字符；手动值及已有带连字符地址继续兼容 |
| description | 否 | string | — | 描述，最多320字符 |
| sortOrder | 否 | integer | 0 | 排序 |

### 请求示例
```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/product-categories/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","slug":"example-content"}'
```

### 响应结构
data 为分类对象：id/name/slug/description/sortOrder/createdAt/updatedAt；分类列表条目含 `_count.products`。

## DELETE /api/open/v1/product-categories/{id} · 产品分类·删除

可用性：API Key 可调用（权限 `products:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/product-categories/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时 409，保留业务保护。

## POST /api/open/v1/products · 产品·创建

可用性：API Key 可调用（权限 `products:write`）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| coverUrl | 否 | string | — | 四类内容封面，HTTP(S)图片或旧/media地址，最多2048字符 |
| syncWechat | 否 | boolean | false | 本次保存明确同步到微信；仅公开可见生效，默认false，已有任务拒绝重复排队 |
| title | 是 | string | — | 标题，1至200字符 |
| slug | 是 | string | — | URL标识，字母数字和连字符，最多180字符 |
| contentHtml | 是 | string | — | HTML正文，最多300000字符，服务端清洗 |
| summary | 否 | string | — | 摘要最多500字符；公开时至少20字符 |
| status | 否 | string | "draft" | 保存状态；公开内容改地址会按规则建立301 |
| seoTitle | 否 | string | — | SEO标题，最多200字符，留空采用标题 |
| seoDescription | 否 | string | — | SEO描述，最多320字符，留空采用摘要 |
| sortOrder | 否 | integer | 0 | 排序，范围负100000至100000 |
| categoryId | 否 | integer | — | 产品分类ID，null表示无分类 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/products" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>","categoryId":101}'
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## GET /api/open/v1/products · 产品·列表

可用性：API Key 可调用（权限 `products:read`）

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/products?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分页对象：`list/total/pageNo/pageSize`；list 条目为内容对象，字段同「产品·创建」的响应结构（含 coverUrl、wechatPublication 状态及 canRepublish 等操作标志，产品含 categoryId/category）。

## GET /api/open/v1/products/{id} · 产品·详情

可用性：API Key 可调用（权限 `products:read`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/products/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## PUT /api/open/v1/products/{id} · 产品·更新

可用性：API Key 可调用（权限 `products:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 参数（Body，application/json）
与「产品·创建」相同：coverUrl、syncWechat、title、slug、contentHtml、summary、status、seoTitle、seoDescription、sortOrder、categoryId，各字段必选性、类型、默认值与语义同上表。

### 请求示例
```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/products/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>"}'
```

### 响应结构
data 为内容对象，字段同「产品·创建」。公开内容改地址会按规则建立 301；syncWechat 仅公开可见生效，已有任务拒绝重复排队。

## DELETE /api/open/v1/products/{id} · 产品·删除

可用性：API Key 可调用（权限 `products:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/products/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时 409，保留业务保护。

## POST /api/open/v1/cases · 客户案例·创建

可用性：API Key 可调用（权限 `cases:write`）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| coverUrl | 否 | string | — | 封面URL，最多2048字符 |
| syncWechat | 否 | boolean | false | 本次保存明确同步到微信；仅公开可见生效，默认false，已有任务拒绝重复排队 |
| title | 是 | string | — | 标题，1至200字符 |
| slug | 是 | string | — | URL标识，字母数字和连字符，最多180字符 |
| contentHtml | 是 | string | — | HTML正文，最多300000字符，服务端清洗 |
| summary | 否 | string | — | 摘要最多500字符；公开时至少20字符 |
| status | 否 | string | "draft" | 保存状态；公开内容改地址会按规则建立301 |
| seoTitle | 否 | string | — | SEO标题，最多200字符，留空采用标题 |
| seoDescription | 否 | string | — | SEO描述，最多320字符，留空采用摘要 |
| sortOrder | 否 | integer | 0 | 排序，范围负100000至100000 |
| clientName | 否 | string | — | 客户名称，最多180字符 |
| industry | 否 | string | — | 行业，最多120字符 |
| resultSummary | 否 | string | — | 结果摘要，最多500字符 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/cases" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>"}'
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## GET /api/open/v1/cases · 客户案例·列表

可用性：API Key 可调用（权限 `cases:read`）

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/cases?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分页对象：`list/total/pageNo/pageSize`；list 条目为内容对象，字段同「客户案例·创建」的响应结构（含 coverUrl、wechatPublication 状态及 canRepublish 等操作标志，案例含 clientName/industry/resultSummary）。

## GET /api/open/v1/cases/{id} · 客户案例·详情

可用性：API Key 可调用（权限 `cases:read`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/cases/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## PUT /api/open/v1/cases/{id} · 客户案例·更新

可用性：API Key 可调用（权限 `cases:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 参数（Body，application/json）
与「客户案例·创建」相同：coverUrl、syncWechat、title、slug、contentHtml、summary、status、seoTitle、seoDescription、sortOrder、clientName、industry、resultSummary，各字段必选性、类型、默认值与语义同上表。

### 请求示例
```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/cases/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>"}'
```

### 响应结构
data 为内容对象，字段同「客户案例·创建」。公开内容改地址会按规则建立 301；syncWechat 仅公开可见生效，已有任务拒绝重复排队。

## DELETE /api/open/v1/cases/{id} · 客户案例·删除

可用性：API Key 可调用（权限 `cases:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/cases/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时 409，保留业务保护。
