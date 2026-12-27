# 微信服务号同步 — 旺小美官网

配置官网与微信服务号的对接并管理内容发布：先在 wechat/config 配置服务号凭证与默认封面，再对已保存的公开内容（posts/pages/products/cases）发起 publish（链接发布）或 broadcast（群发），并通过 wechat/publication 跟踪任务状态；remove/retry/reset 用于删除微信文章、重试失败任务、重置同步状态，test 只测连接。以下接口均复用后台业务约束与目标校验，不接受操作者字段。

关键口径：queued=true 只表示任务排队，任务状态不等于微信已发表，最终结果以 publication 查询为准（群发按 mass/get 查询）。发布/删除依赖两层确认：accountVersion（publication 返回的当前服务号版本，账号变更后需重新确认）与 publicationUpdatedAt（原样回传 publication.updatedAt，防止重复提交旧确认/删除过期任务）。republish 仅限同账号确定成功（SUCCEEDED）或删除任务已确认删除/明确删除失败的内容；处理中/不确定任务一律禁止操作，UNCERTAIN 禁止自动重发，普通调用不会重复已成功的群发。

## 接口一览

| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 服务号配置查询 | GET | /api/open/v1/wechat/config | wechat:read | Key 可调用 |
| 服务号配置更新 | PUT | /api/open/v1/wechat/config | wechat:write | Key 可调用 |
| 发布到微信 | POST | /api/open/v1/wechat/publish | type对应posts/pages/products/cases:write | Key 可调用 |
| 发布状态查询 | GET | /api/open/v1/wechat/publication | type对应posts/pages/products/cases:read | Key 可调用 |
| 删除微信文章 | POST | /api/open/v1/wechat/remove | type对应posts/pages/products/cases:write | Key 可调用 |
| 重试失败任务 | POST | /api/open/v1/wechat/retry | type对应posts/pages/products/cases:write | Key 可调用 |
| 重置同步状态 | POST | /api/open/v1/wechat/reset | type对应posts/pages/products/cases:write | Key 可调用 |
| 连接测试 | POST | /api/open/v1/wechat/test | wechat:write | Key 可调用 |

## GET /api/open/v1/wechat/config · 服务号配置查询

可用性：API Key 可调用（权限 `wechat:read`）。

### 参数

无。

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/wechat/config" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：name/appId/enabled/author/coverPath/version/secretConfigured/encryptionReady。
- 不返回 AppSecret 或加密原文。

## PUT /api/open/v1/wechat/config · 服务号配置更新

可用性：API Key 可调用（权限 `wechat:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 服务号名称1至120字符 |
| appId | 是 | string | — | wx开头16位十六进制AppID |
| appSecret | 否 | string | — | 32位十六进制密钥；留空保留，首次/更换AppID必填，不回显 |
| author | 是 | string | — | 作者最多16字符 |
| coverPath | 是 | string | — | 本站登记的腾讯CDN默认封面或旧/media地址；内容有已保存coverUrl时优先用内容封面，此字段作兜底 |
| enabled | 是 | boolean | — | 允许内容同步；仅内容保存时明确syncWechat=true才排队 |
| version | 是 | integer | — | 上次读取版本，防止覆盖其他修改 |

### 请求示例

```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/wechat/config" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","appId":"wx0000000000000000","author":"编辑部","coverPath":"","enabled":false,"version":1}'
```

### 响应结构

- data：name/appId/enabled/author/coverPath/version/secretConfigured/encryptionReady；不返回 AppSecret 或加密原文。

## POST /api/open/v1/wechat/publish · 发布到微信

可用性：API Key 可调用（权限为 `type` 对应 posts/pages/products/cases 的 `:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| type | 是 | string | — | 内容类型 |
| id | 是 | integer | — | 已保存公开内容ID；无任务可补发，成功自由发表可转群发 |
| delivery | 是 | string | — | 群发会推送全部关注者并占用额度；publish仅链接 |
| confirm | 是 | boolean | — | 必须显式true确认外发 |
| accountVersion | 是 | integer | — | publication返回的当前服务号版本，变更后需重新确认 |
| republish | 否 | boolean | false | 明确重新发布为新文章，旧文保留；仅同账号确定SUCCEEDED，或operation=delete且CANCELLED（已确认删除）或FAILED（明确删除失败）可用 |
| publicationUpdatedAt | 否 | string | — | republish=true时必填，原样传publication.updatedAt，防止重复提交旧确认 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/wechat/publish" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"type":"pages","id":1,"delivery":"publish","confirm":true,"accountVersion":1}'
```

### 响应结构

- queued=true 和 delivery 只表示排队，不代表微信已发表。
- broadcast 使用同一医美模板创建草稿并直接 mass/sendall，不另外 freepublish；群发需账户权限/额度/管理员确认，按 mass/get 查询最终结果，不保证所有关注者收到或主页立即展示。
- 仅 republish=true 且传当前 publicationUpdatedAt 可将同账号确定成功（SUCCEEDED），或删除任务 operation=delete 且 CANCELLED（已确认删除）/FAILED（明确删除失败）的内容创建为新文章：使用当前已保存正文/封面，保留仍存在的旧文章及远端标识历史；已删除正文不会恢复；新任务重新生成草稿及请求 ID。
- 删除失败时旧文章可能仍存在，新发布不会替代删除；处理中/不确定任务均禁止；普通调用不重复已成功群发。

## GET /api/open/v1/wechat/publication · 发布状态查询

可用性：API Key 可调用（权限为 `type` 对应 posts/pages/products/cases 的 `:read`）。

### 参数

**Query**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| type | 是 | string | — | posts/pages/products/cases |
| id | 否 | integer | — | 内容ID，可省略查看配置 |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/wechat/publication?type=pages&id=1" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：account(enabled,name,coverPath,version)/firstPublicAt/eligible/canPublish/canBroadcast/publication(delivery,state,articleUrl,lastError,attempts,updatedAt,canRetry,canReset,canDelete,canRepublish,operation,accountChanged,resetReason,requestId)。
- account.version 即发布/删除接口所需 accountVersion 的来源；publication.updatedAt 原样作为 publicationUpdatedAt 回传。

## POST /api/open/v1/wechat/remove · 删除微信文章

可用性：API Key 可调用（权限为 `type` 对应 posts/pages/products/cases 的 `:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| type | 是 | string | — | 内容类型 |
| id | 是 | integer | — | 内容ID |
| confirm | 是 | boolean | — | 不可逆删除微信正文，必须true；官网保留，群发卡片可能仍存在 |
| accountVersion | 是 | integer | — | 当前服务号版本 |
| publicationUpdatedAt | 是 | string | — | publication.updatedAt原样传入，防止删除过期任务 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/wechat/remove" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"type":"pages","id":1,"confirm":true,"accountVersion":1,"publicationUpdatedAt":"2027-12-01T00:00:00Z"}'
```

### 响应结构

- queued=true / operation=delete 仅表示删除排队。worker 按原 publish/broadcast 调用 freepublish/delete(index=1) 或 mass/delete(article_idx=1)；成功后 CANCELLED、operation=delete。
- 不可逆：官网保留，群发卡片仍可能存在，同文多次群发可能一并失效。
- 仅确定成功且有标识/同账号、无活动租约可删；删除明确失败可再确认，UNCERTAIN 禁止重试，不会重新发文。

## POST /api/open/v1/wechat/retry · 重试失败任务

可用性：API Key 可调用（权限为 `type` 对应 posts/pages/products/cases 的 `:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| type | 是 | string | — | 内容类型 |
| id | 是 | integer | — | 内容ID；仅FAILED任务可重试，UNCERTAIN禁止自动重发 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/wechat/retry" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"type":"pages","id":1}'
```

### 响应结构

- queued=true 只表示已排队，不代表微信已发表。
- 后续查询 publication；仅 FAILED 可重试。

## POST /api/open/v1/wechat/reset · 重置同步状态

可用性：API Key 可调用（权限为 `type` 对应 posts/pages/products/cases 的 `:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| type | 是 | string | — | 内容类型 |
| id | 是 | integer | — | 内容ID；清除官网旧同步状态后按当前服务号重新排队 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/wechat/reset" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"type":"pages","id":1}'
```

### 响应结构

- queued=true 只表示已排队，不代表微信已发表。
- 仅公开内容的明确 FAILED 任务，或配置已变且无活动租约的 QUEUED/PREPARING/DRAFT_READY 可清除；SUCCEEDED/UNCERTAIN/写入中/已删除封禁任务拒绝。
- 清除后绑定当前服务号，保留旧任务历史，不删除微信草稿或文章。

## POST /api/open/v1/wechat/test · 连接测试

可用性：API Key 可调用（权限 `wechat:write`）。

### 参数

无。

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/wechat/test" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：message 连接结果；只获取接口凭据，不创建或发表文章。
