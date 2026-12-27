# 友情链接、重定向与 GEO/SEO — 旺小美官网

覆盖三块站外/站内 SEO 相关能力：页脚友情链接的增删改查（按显示范围与排序控制展示）、旧路径到新路径的重定向规则管理（含写入前的校验 check），以及站内内容的 GEO/SEO 校验（触发检查与查询校验结果）。

所有接口均复用后台业务约束与目标校验，不接受操作者字段。Path 参数中 id 为目标标识：内容/人员类为正整数，Key/会话类为 UUID。

## 接口一览

| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 友情链接查询 | GET | /api/open/v1/friend-links | friend-links:read | Key 可调用 |
| 友情链接创建 | POST | /api/open/v1/friend-links | friend-links:write | Key 可调用 |
| 友情链接更新详情 | PUT | /api/open/v1/friend-links/{id} | friend-links:write | Key 可调用 |
| 友情链接删除 | DELETE | /api/open/v1/friend-links/{id} | friend-links:write | Key 可调用 |
| 重定向查询 | GET | /api/open/v1/redirects | redirects:read | Key 可调用 |
| 重定向创建 | POST | /api/open/v1/redirects | redirects:write | Key 可调用 |
| 重定向更新详情 | PUT | /api/open/v1/redirects/{id} | redirects:write | Key 可调用 |
| 重定向删除 | DELETE | /api/open/v1/redirects/{id} | redirects:write | Key 可调用 |
| 重定向校验 | POST | /api/open/v1/redirects/check | redirects:read | Key 可调用 |
| GEO/SEO 检查创建 | POST | /api/open/v1/seo/check | seo:read | Key 可调用 |
| GEO/SEO 查询 | GET | /api/open/v1/seo | seo:read | Key 可调用 |

## GET /api/open/v1/friend-links · 友情链接查询

可用性：API Key 可调用（权限 `friend-links:read`）。

### 参数（Query）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 20 | 此接口固定每页20；传入其他合法值不改变实际分页 |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/friend-links?pageNo=1" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

分页列表：data 含 list/total/pageNo/pageSize，另返回 items/count/page/pageSize/canWrite，固定每页20。记录字段：id/name/url/scope/enabled/sortOrder/createdAt/updatedAt；公开站点仅返回已启用链接，按范围在页脚左列导航下显示，target=_blank 且 noopener noreferrer。

## POST /api/open/v1/friend-links · 友情链接创建

可用性：API Key 可调用（权限 `friend-links:write`）。

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 链接名称1至120字符 |
| url | 是 | string | — | 无凭证的HTTP(S)地址，最多2048字符；启用后公开 |
| scope | 是 | string | — | HOME仅首页，INNER仅官网内页，ALL所有官网页面；不含后台 |
| enabled | 是 | boolean | — | 是否启用 |
| sortOrder | 是 | integer | — | 排序，负100000至100000，越小越靠前 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/friend-links" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"合成站点","url":"https://partner.example.invalid/","scope":"HOME","enabled":false,"sortOrder":1}'
```

### 响应结构

创建返回单条记录，字段：id/name/url/scope/enabled/sortOrder/createdAt/updatedAt；启用后公开站点按范围在页脚左列导航下显示，target=_blank 且 noopener noreferrer。

## PUT /api/open/v1/friend-links/{id} · 友情链接更新详情

可用性：API Key 可调用（权限 `friend-links:write`）。

### 参数（Path）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 链接名称1至120字符 |
| url | 是 | string | — | 无凭证的HTTP(S)地址，最多2048字符；启用后公开 |
| scope | 是 | string | — | HOME仅首页，INNER仅官网内页，ALL所有官网页面；不含后台 |
| enabled | 是 | boolean | — | 是否启用 |
| sortOrder | 是 | integer | — | 排序，负100000至100000，越小越靠前 |

### 请求示例

```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/friend-links/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"合成站点","url":"https://partner.example.invalid/","scope":"HOME","enabled":false,"sortOrder":1}'
```

### 响应结构

更新返回单条记录，字段：id/name/url/scope/enabled/sortOrder/createdAt/updatedAt；启用后公开站点按范围在页脚左列导航下显示，target=_blank 且 noopener noreferrer。

## DELETE /api/open/v1/friend-links/{id} · 友情链接删除

可用性：API Key 可调用（权限 `friend-links:write`）。

### 参数（Path）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 请求示例

```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/friend-links/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时返回 409，保留业务保护。

## GET /api/open/v1/redirects · 重定向查询

可用性：API Key 可调用（权限 `redirects:read`）。

### 参数（Query）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 20 | 此接口固定每页20；传入其他合法值不改变实际分页 |
| q | 否 | string | — | 人员邮箱/重定向路径搜索 |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/redirects?pageNo=1" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

分页列表：data 含 list/total/pageNo/pageSize，固定每页20。记录字段：id/fromPath/toPath/statusCode/createdAt。

## POST /api/open/v1/redirects · 重定向创建

可用性：API Key 可调用（权限 `redirects:write`）。

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| fromPath | 是 | string | — | 旧站内路径，无query/hash |
| toPath | 是 | string | — | 目标站内路径，须为可访问内容/目录，无循环 |
| statusCode | 否 | integer | 301 | 跳转状态码 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/redirects" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"fromPath":"/old-example","toPath":"/news"}'
```

### 响应结构

data 返回 id/fromPath/toPath/statusCode/createdAt。建议创建前先用 redirects/check 校验。

## PUT /api/open/v1/redirects/{id} · 重定向更新详情

可用性：API Key 可调用（权限 `redirects:write`）。

### 参数（Path）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| fromPath | 是 | string | — | 旧站内路径，无query/hash |
| toPath | 是 | string | — | 目标站内路径，须为可访问内容/目录，无循环 |
| statusCode | 否 | integer | 301 | 跳转状态码 |

### 请求示例

```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/redirects/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"fromPath":"/old-example","toPath":"/news"}'
```

### 响应结构

data 返回 id/fromPath/toPath/statusCode/createdAt。

## DELETE /api/open/v1/redirects/{id} · 重定向删除

可用性：API Key 可调用（权限 `redirects:write`）。

### 参数（Path）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 请求示例

```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/redirects/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

data 返回 ok=true 或 revoked=true，目标已删除/撤销；有内容引用时返回 409，保留业务保护。

## POST /api/open/v1/redirects/check · 重定向校验

可用性：API Key 可调用（权限 `redirects:read`）。仅校验，不写入规则。

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| fromPath | 是 | string | — | 旧站内路径，无query/hash |
| toPath | 是 | string | — | 目标站内路径，须为可访问内容/目录，无循环 |
| statusCode | 否 | integer | 301 | 跳转状态码 |
| id | 否 | integer | — | 校验现有规则时填写ID |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/redirects/check" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"fromPath":"/old-example","toPath":"/news","statusCode":301,"id":101}'
```

### 响应结构

data 返回校验数据及 message，不写规则。

## POST /api/open/v1/seo/check · GEO/SEO 检查创建

可用性：API Key 可调用（权限 `seo:read`）。

### 参数

无。

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/seo/check" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

data 返回 checkedAt/results/pending/scope。检查结果不代表搜索收录或 AI 引用。

## GET /api/open/v1/seo · GEO/SEO 查询

可用性：API Key 可调用（权限 `seo:read`）。

### 参数（Query）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 20 | 此接口固定每页20；传入其他合法值不改变实际分页 |
| type | 否 | string | — | pages/posts/products/cases，默认pages |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/seo?pageNo=1&type=pages" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

data 返回 origin/warnings/type/page/count/pageSize/entries/items；开放分页另提供 list/total/pageNo/pageSize，每页20。每项字段：id/title/status/slug/editUrl/path/validation(score,errors,warnings)，不是完整内容或 SEO 字段对象。
