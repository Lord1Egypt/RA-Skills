# 新闻与内容支撑 — 旺小美官网

管理旺小美官网的新闻资讯：新闻分类（categories）维护新闻分组，新闻（posts）承载标题、slug、HTML 正文、SEO 字段与分类归属，两组资源均提供创建、列表、详情、更新、删除五个操作。内容预览（content-preview）按对应模块的创建字段生成预览，只预览不保存；图片上传（uploads）把本地图片上传为腾讯 CDN URL，供封面与正文引用。四类内容读取状态为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED，写入为小写连字符枚举；所有接口均可用 API Key 调用。

## 接口一览
| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 新闻分类·创建 | POST | /api/open/v1/categories | posts:write | Key 可调用 |
| 新闻分类·列表 | GET | /api/open/v1/categories | posts:read | Key 可调用 |
| 新闻分类·详情 | GET | /api/open/v1/categories/{id} | posts:read | Key 可调用 |
| 新闻分类·更新 | PUT | /api/open/v1/categories/{id} | posts:write | Key 可调用 |
| 新闻分类·删除 | DELETE | /api/open/v1/categories/{id} | posts:write | Key 可调用 |
| 新闻·创建 | POST | /api/open/v1/posts | posts:write | Key 可调用 |
| 新闻·列表 | GET | /api/open/v1/posts | posts:read | Key 可调用 |
| 新闻·详情 | GET | /api/open/v1/posts/{id} | posts:read | Key 可调用 |
| 新闻·更新 | PUT | /api/open/v1/posts/{id} | posts:write | Key 可调用 |
| 新闻·删除 | DELETE | /api/open/v1/posts/{id} | posts:write | Key 可调用 |
| 内容预览·创建 | POST | /api/open/v1/content-preview | 任一内容模块:write（uploads另允许wechat:write/settings:write） | Key 可调用 |
| 图片上传·创建 | POST | /api/open/v1/uploads | 任一内容模块:write（uploads另允许wechat:write/settings:write） | Key 可调用 |

## POST /api/open/v1/categories · 新闻分类·创建

可用性：API Key 可调用（权限 `posts:write`）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 分类名1至120字符 |
| slug | 是 | string | — | 分类URL标识，最多120字符；后台自动生成紧凑拼音，不加连字符；手动值及已有带连字符地址继续兼容 |
| description | 否 | string | — | 描述，最多320字符 |
| sortOrder | 否 | integer | 0 | 排序 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/categories" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","slug":"example-content"}'
```

### 响应结构
data 为分类对象：id/name/slug/description/sortOrder/createdAt/updatedAt；分类列表条目含 `_count.posts`。

## GET /api/open/v1/categories · 新闻分类·列表

可用性：API Key 可调用（权限 `posts:read`）

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/categories?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分页对象：`list/total/pageNo/pageSize`；list 条目为分类对象 id/name/slug/description/sortOrder/createdAt/updatedAt，含 `_count.posts`。

## GET /api/open/v1/categories/{id} · 新闻分类·详情

可用性：API Key 可调用（权限 `posts:read`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/categories/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分类对象：id/name/slug/description/sortOrder/createdAt/updatedAt；分类列表条目含 `_count.posts`。

## PUT /api/open/v1/categories/{id} · 新闻分类·更新

可用性：API Key 可调用（权限 `posts:write`）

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
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/categories/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","slug":"example-content"}'
```

### 响应结构
data 为分类对象：id/name/slug/description/sortOrder/createdAt/updatedAt；分类列表条目含 `_count.posts`。

## DELETE /api/open/v1/categories/{id} · 新闻分类·删除

可用性：API Key 可调用（权限 `posts:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/categories/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时 409，保留业务保护。

## POST /api/open/v1/posts · 新闻·创建

可用性：API Key 可调用（权限 `posts:write`）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| coverUrl | 否 | string | — | HTTP(S)图片地址或旧/media地址，最多2048字符 |
| syncWechat | 否 | boolean | false | 本次保存明确同步到微信；仅公开可见生效，默认false，已有任务拒绝重复排队 |
| title | 是 | string | — | 标题，1至200字符 |
| slug | 是 | string | — | URL标识，字母数字和连字符，最多180字符 |
| contentHtml | 是 | string | — | HTML正文，最多300000字符，服务端清洗 |
| summary | 否 | string | — | 摘要最多500字符；公开时至少20字符 |
| status | 否 | string | "draft" | 保存状态；公开内容改地址会按规则建立301 |
| seoTitle | 否 | string | — | SEO标题，最多200字符，留空采用标题 |
| seoDescription | 否 | string | — | SEO描述，最多320字符，留空采用摘要 |
| sortOrder | 否 | integer | 0 | 排序，范围负100000至100000 |
| categoryId | 否 | integer | — | 新闻分类ID，null表示无分类 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/posts" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>","summary":"示例摘要，保存或发布前请核实真实内容和授权。","status":"published-visible","categoryId":101}'
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## GET /api/open/v1/posts · 新闻·列表

可用性：API Key 可调用（权限 `posts:read`）

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/posts?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为分页对象：`list/total/pageNo/pageSize`；list 条目为内容对象 id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## GET /api/open/v1/posts/{id} · 新闻·详情

可用性：API Key 可调用（权限 `posts:read`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/posts/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 为内容对象：id/title/slug/summary/contentHtml/seoTitle/seoDescription/status/sortOrder/createdAt/updatedAt/publishedAt；四类均含 coverUrl，分页列表含 wechatPublication 状态及 canRepublish 等操作标志；新闻含 categoryId/category，案例含 clientName/industry/resultSummary，产品含 categoryId/category。读取 status 为 DRAFT/PUBLISHED_VISIBLE/PUBLISHED_UNLISTED；写入为小写连字符枚举。

## PUT /api/open/v1/posts/{id} · 新闻·更新

可用性：API Key 可调用（权限 `posts:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 参数（Body，application/json）
与「新闻·创建」相同：coverUrl、syncWechat、title、slug、contentHtml、summary、status、seoTitle、seoDescription、sortOrder、categoryId，各字段必选性、类型、默认值与语义同上表。

### 请求示例
```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/posts/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"title":"合成内容标题","slug":"example-content","contentHtml":"<h2>示例问题</h2><p>示例正文，保存或发布前请核实真实内容和授权。</p>"}'
```

### 响应结构
data 为内容对象，字段同「新闻·创建」。公开内容改地址会按规则建立 301；syncWechat 仅公开可见生效，已有任务拒绝重复排队。

## DELETE /api/open/v1/posts/{id} · 新闻·删除

可用性：API Key 可调用（权限 `posts:write`）

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识（内容为正整数） |

### 请求示例
```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/posts/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时 409，保留业务保护。

## POST /api/open/v1/content-preview · 内容预览·创建

可用性：API Key 可调用（权限 `任一内容模块:write`，uploads 另允许 wechat:write/settings:write）

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| type | 是 | string | — | 内容类型 |
| content | 是 | object | — | 对应内容创建字段，见同模块写入参数；只预览不保存 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/content-preview" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"type":"pages","content":{"title":"合成预览","contentHtml":"<h2>示例问题</h2><p>合成预览正文。</p>"}}'
```

### 响应结构
data 含 title/summary/resultSummary/contentHtml/validation；四类内容额外返回 wechatHtml，使用微信同款内联模板并渲染 Markdown 副本。官网正文不改，图片尚未转存微信；仅预览，不保存、不发表、不群发。

## POST /api/open/v1/uploads · 图片上传·创建

可用性：API Key 可调用（权限 `任一内容模块:write`，uploads 另允许 wechat:write/settings:write）

### 参数（Form Data，multipart/form-data）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| file | 是 | file | — | 单张静态PNG/JPEG/WebP，5MiB以内/20MP以内，解码去元数据后上传腾讯云 |
| publicMediaConsent | 是 | string | — | 必须为yes，确认图片允许公开 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/uploads" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  --form-string 'publicMediaConsent=yes' \
  -F 'file=@./example.png;type=image/png'
```

### 响应结构
data 含 url/width/height；url 为服务端校验并登记的腾讯 CDN URL，新上传路径去掉末尾 devenv/testenv/prodenv 环境目录，旧 URL 不变。上传不等于内容保存；图片一旦上传可能公开访问。
