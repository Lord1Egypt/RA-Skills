# 人员 / API Key / 站点设置 / 操作日志 — 旺小美官网

管理官网后台人员（users）与开放平台 API Key（open-platform）：人员支持查询、创建、更新、启停、删除、重置密码；API Key 支持查询、创建、更新、撤销、轮换，完整明文 Key 只在创建/轮换响应出现一次。本文件另含站点设置（config）查询/更新与操作日志（logs）审计查询。

权限口径：人员管理和 Key 管理需显式 scope，不能通过创建高权人员或轮换高权 Key 越权——下级 Key 的权限与有效期不得超过当前 Key，到期最长一年。机器管理人员通过 users 接口，管理自身凭证通过 open-platform 接口。以下所有接口均复用后台业务约束与目标校验，不接受操作者字段。

## 接口一览

| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 人员查询（列表） | GET | /api/open/v1/users | users:read | Key 可调用 |
| 创建人员 | POST | /api/open/v1/users | users:write | Key 可调用 |
| 更新人员 | PUT | /api/open/v1/users/{id} | users:write | Key 可调用 |
| 启用/停用人员 | PATCH | /api/open/v1/users/{id} | users:write | Key 可调用 |
| 删除人员 | DELETE | /api/open/v1/users/{id} | users:write | Key 可调用 |
| 重置人员密码 | POST | /api/open/v1/users/{id}/reset-password | users:write | Key 可调用 |
| API Key 列表 | GET | /api/open/v1/open-platform | open-platform:read | Key 可调用 |
| 创建 API Key | POST | /api/open/v1/open-platform | open-platform:write | Key 可调用 |
| 更新 API Key | PUT | /api/open/v1/open-platform/{id} | open-platform:write | Key 可调用 |
| 删除/撤销 API Key | DELETE | /api/open/v1/open-platform/{id} | open-platform:write | Key 可调用 |
| 轮换 API Key | POST | /api/open/v1/open-platform/{id}/rotate | open-platform:write | Key 可调用 |
| API Key 明文查看 | POST | /api/open/v1/open-platform/{id}/reveal | 仅本站浏览器会话 ADMIN | 仅后台会话（Key 调用一律 403） |
| 站点设置查询 | GET | /api/open/v1/config | settings:read | Key 可调用 |
| 站点设置更新 | POST | /api/open/v1/config | settings:write | Key 可调用 |
| 操作日志查询 | GET | /api/open/v1/logs | logs:read | Key 可调用 |

## GET /api/open/v1/users · 人员查询

可用性：API Key 可调用（权限 `users:read`）。

### 参数

**Query**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 20 | 此接口固定每页20；传入其他合法值不改变实际分页 |
| q | 否 | string | — | 人员邮箱/重定向路径搜索 |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/users?pageNo=1&q=editor" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- 开放信封分页字段 list/total/pageNo/pageSize，pageSize 固定 20；后台字段为 items/count/page/modules（模块权限清单）。
- 每项：id/email/role/enabled/activationRequired/mustChangePassword/permissions/lastLoginAt/createdAt。

## POST /api/open/v1/users · 创建人员

可用性：API Key 可调用（权限 `users:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| email | 是 | string | — | 邮箱，最多190字符；仅创建填写 |
| role | 否 | string | "EDITOR" | 角色；创建默认EDITOR，ADMIN拥有全部权限 |
| permissions | 否 | array | [] | 模块:read/write数组，操作权限须同时授予查看；机器不能扩大已有权限 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/users" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"email":"example@example.invalid","role":"EDITOR","permissions":["pages:read"]}'
```

### 响应结构

- 返回 user/temporaryPassword/activationQueued。
- 已配置启用邮箱时创建只排队一次性设密邮件，不代表送达。

## PUT /api/open/v1/users/{id} · 更新人员

可用性：API Key 可调用（权限 `users:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；人员为正整数 |

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| role | 是 | string | "EDITOR" | 角色；创建默认EDITOR，ADMIN拥有全部权限 |
| permissions | 是 | array | — | 模块:read/write数组，操作权限须同时授予查看；机器不能扩大已有权限 |
| enabled | 是 | boolean | — | 是否启用；停用/改权使会话失效 |

### 请求示例

```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/users/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"role":"EDITOR","permissions":["pages:read"],"enabled":false}'
```

### 响应结构

- 返回人员对象，字段同列表每项：id/email/role/enabled/activationRequired/mustChangePassword/permissions/lastLoginAt/createdAt。

## PATCH /api/open/v1/users/{id} · 启用/停用人员

可用性：API Key 可调用（权限 `users:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；人员为正整数 |

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| enabled | 是 | boolean | — | 明确启用或停用；不改角色/权限，旧会话失效；禁止当前账号及停用最后可用超管 |

### 请求示例

```bash
curl -sS -X PATCH "https://www.wangxiaomei.cn/api/open/v1/users/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"enabled":false}'
```

### 响应结构

- 返回人员对象，字段同列表每项。

## DELETE /api/open/v1/users/{id} · 删除人员

可用性：API Key 可调用（权限 `users:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；人员为正整数 |

### 请求示例

```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/users/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：ok=true。
- 必须先停用；禁止删除当前账号；保留内容、审计快照，统计关联置空；删除账号及设密 token、取消待发设密邮件。

## POST /api/open/v1/users/{id}/reset-password · 重置人员密码

可用性：API Key 可调用（权限 `users:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；人员为正整数 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/users/101/reset-password" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- 返回 temporaryPassword/activationQueued；不是普通人员对象。
- 已配置启用邮箱时只排队激活或设密邮件，temporaryPassword=null；未配置邮箱才返回临时密码。

## GET /api/open/v1/open-platform · API Key 列表

可用性：API Key 可调用（权限 `open-platform:read`）。

### 参数

**Query**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/open-platform?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- 开放信封分页字段 list/total/pageNo/pageSize（默认 pageSize 25）。
- list 每项：id/name/prefix/permissions（JSON 数组字符串）/enabled/expiresAt/revokedAt/lastUsedAt/createdAt。
- 列表不返回完整 Key、secretHash 或 secretEncrypted，认证继续按摘要校验；完整明文仅在创建/轮换响应出现一次，超管会话可经 reveal 受审计查看。

## POST /api/open/v1/open-platform · 创建 API Key

可用性：API Key 可调用（权限 `open-platform:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | Key名称1至120字符，用于操作日志 |
| permissions | 是 | array | — | 模块:read/write数组，操作权限须同时授予查看；机器不能扩大已有权限 |
| expiresAt | 是 | string | — | UTC ISO8601到期时间，未来一年以内且不超过调用Key有效期 |
| enabled | 否 | boolean | true | 是否启用 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/open-platform" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","permissions":["pages:read"],"expiresAt":"2027-12-01T00:00:00Z"}'
```

### 响应结构

- 返回 key 对象：id/name/prefix/permissions（JSON 数组字符串）/enabled/expiresAt/revokedAt/lastUsedAt/createdAt。
- 创建返回 secret：完整明文 Key 只在创建/轮换响应出现这一次，列表仅回 prefix，不返回完整 Key、secretHash 或 secretEncrypted，认证继续按摘要校验。

## PUT /api/open/v1/open-platform/{id} · 更新 API Key

可用性：API Key 可调用（权限 `open-platform:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | string(UUID) | — | 目标标识；Key 为 UUID |

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | Key名称1至120字符，用于操作日志 |
| permissions | 是 | array | — | 模块:read/write数组，操作权限须同时授予查看；机器不能扩大已有权限 |
| expiresAt | 是 | string | — | UTC ISO8601到期时间，未来一年以内且不超过调用Key有效期 |
| enabled | 否 | boolean | true | 是否启用 |

### 请求示例

```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/open-platform/00000000-0000-4000-8000-000000000001" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"name":"合成站点","permissions":["pages:read"],"expiresAt":"2027-12-01T00:00:00Z"}'
```

### 响应结构

- 返回 key 对象，字段同列表每项；仅创建/轮换返回 secret。

## DELETE /api/open/v1/open-platform/{id} · 删除/撤销 API Key

可用性：API Key 可调用（权限 `open-platform:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | string(UUID) | — | 目标标识；Key 为 UUID |

### 请求示例

```bash
curl -sS -X DELETE "https://www.wangxiaomei.cn/api/open/v1/open-platform/00000000-0000-4000-8000-000000000001" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：ok=true 或 revoked=true，目标已删除/撤销。
- 有内容引用时 409，保留业务保护。

## POST /api/open/v1/open-platform/{id}/rotate · 轮换 API Key

可用性：API Key 可调用（权限 `open-platform:write`）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | string(UUID) | — | 目标标识；Key 为 UUID |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/open-platform/00000000-0000-4000-8000-000000000001/rotate" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- 返回新 key 对象（字段同列表每项），并返回 secret：完整明文 Key 只在创建/轮换响应出现这一次。
- 列表不返回完整 Key、secretHash 或 secretEncrypted；认证继续校验摘要。

## POST /api/open/v1/open-platform/{id}/reveal · API Key 明文查看

可用性：仅本站后台会话（权限「仅本站浏览器会话 ADMIN」；API Key 调用一律 403，提示用户登录官网后台手工操作）。

### 参数

**Path**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | string(UUID) | — | 目标标识；Key 为 UUID |

### 请求示例

```bash
# 预期 403：此能力仅允许本站后台管理员会话；实际请在官网后台用同站管理员会话操作
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/open-platform/00000000-0000-4000-8000-000000000001/reveal" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：secret 为完整 Key。
- POST 同站校验、no-store、审计只记操作不记录密钥。
- 历史仅摘要的 Key 返回 409，需明确轮换并更新调用方；不会自动轮换。
- Key 调用的拒绝信封：`{"code":"403","msg":"此能力仅允许后台管理员会话","data":null,"requestId":"..."}`

## GET /api/open/v1/config · 站点设置查询

可用性：API Key 可调用（权限 `settings:read`）。

### 参数

无。

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/config" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- data：id/companyName/contactQrUrl/videoQrUrl/siteName/siteUrl/brandStatement/siteDescription/contactName/phone/email/address/icpNumber/icpUrl/logoPath/faviconPath/createdAt/updatedAt。

## POST /api/open/v1/config · 站点设置更新

可用性：API Key 可调用（权限 `settings:write`）。

### 参数

**Body（application/json）**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| siteName | 是 | string | — | 站点名称1至160字符；用于页面标题和页脚品牌 |
| siteUrl | 否 | string | — | HTTP(S)站点根地址，无路径/凭证/查询参数 |
| brandStatement | 否 | string | — | 品牌标准表述，最多500字符；用于首页标题后半段和页脚说明，空则隐藏页脚说明 |
| siteDescription | 否 | string | — | 站点描述，最多320字符 |
| companyName | 否 | string | — | 页脚版权公司名称，最多160字符；留空使用站点名称，省略更新保留 |
| contactName | 否 | string | — | 公开联系人，最多120字符；页脚显示在电话上方，空字符串隐藏，省略更新保留 |
| contactQrUrl | 否 | string | — | 公开联系二维码图片HTTP(S)或已上传/media地址，最多2048；空字符串清除，省略更新保留 |
| videoQrUrl | 否 | string | — | 公开视频号二维码HTTP(S)或已上传/media地址，最多2048；空字符串清除，省略更新保留 |
| phone | 否 | string | — | 业务联系电话，最多80字符 |
| email | 否 | string | — | 业务联系邮箱，最多190字符 |
| address | 否 | string | — | 地址，最多255字符 |
| icpNumber | 否 | string | — | 备案号，最多120字符 |
| icpUrl | 否 | string | — | 备案链接，最多500字符 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/config" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  --data '{"siteName":"合成站点"}'
```

### 响应结构

- data：返回更新后的站点设置，字段同站点设置查询。

## GET /api/open/v1/logs · 操作日志查询

可用性：API Key 可调用（权限 `logs:read`）。

### 参数

**Query**

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |
| module | 否 | string | — | 模块 |
| action | 否 | string | — | create/update/delete/check等动作 |
| actorName | 否 | string | — | 操作人名称包含匹配 |
| actorType | 否 | string | — | USER/API_KEY/SYSTEM/ANONYMOUS |
| result | 否 | string | — | PENDING/SUCCESS/FAILED/DENIED/UNKNOWN |
| requestId | 否 | string | — | 请求UUID |
| targetId | 否 | string | — | 目标ID |
| start | 否 | string | — | 开始UTC ISO8601 |
| end | 否 | string | — | 结束UTC ISO8601，不包含 |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/logs?pageNo=1&result=SUCCESS&start=2026-12-01T00:00:00Z&end=2026-12-02T00:00:00Z" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

- 开放信封分页字段 list/total/pageNo/pageSize（默认 pageSize 25）。
- list 每项：id/receivedAt/requestId/actorType/actorId/actorName/module/action/targetType/targetId/targetName/result/statusCode/durationMs/ip/ipSource/fields。
- targetName 是操作时可信目标名称快照，可空且最多255字符；改名、删除不追溯修改，旧日志为空表示历史未记录名称，不查询当前名称冒充历史。
- module/action 保留原码，后台映射中文且未知值保留。
- start 包含、end 不包含，逆序或相等返回 422。
- Key 操作人名称快照不会随以后改名改变；PENDING/UNKNOWN 需人工核对；日志不可删除修改。
