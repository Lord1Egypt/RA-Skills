# 预约线索与 Webhook — 旺小美官网

管理官网预约线索：查询线索列表与跟进状态、更新跟进状态，并可将线索外发到内部机器人（发送前需先查询机器人配置获取当前版本号）。机器人平台的 webhook 配置（飞书/企业微信/钉钉的地址与签名密钥）仅支持登录官网后台以管理员会话操作，开放路径用 API Key 调用一律 403。

所有接口均复用后台业务约束与目标校验，不接受操作者字段。Path 参数中 id 为目标标识：内容/人员类为正整数，Key/会话类为 UUID。

## 接口一览

| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 预约线索查询 | GET | /api/open/v1/leads | leads:read | Key 可调用 |
| 预约线索更新详情 | PUT | /api/open/v1/leads/{id} | leads:write | Key 可调用 |
| 预约线索通知创建/执行 | POST | /api/open/v1/leads/{id}/notify | leads:write | Key 可调用 |
| 机器人配置查询 | GET | /api/open/v1/leads/robot | leads:read | Key 可调用 |
| Webhook 配置查询 | GET | /api/open/v1/webhook/config | 仅后台 ADMIN | 仅后台会话 |
| Webhook 配置更新 | PUT | /api/open/v1/webhook/config | 仅后台 ADMIN | 仅后台会话 |

## GET /api/open/v1/leads · 预约线索查询

可用性：API Key 可调用（权限 `leads:read`）。

### 参数（Query）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |
| q | 否 | string | — | 姓名/机构/联系方式搜索，最多200字符 |
| status | 否 | string | — | ALL/NEW/CONTACTED/QUALIFIED/CLOSED/SPAM |

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/leads?pageNo=1&pageSize=25&status=NEW" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

分页列表：data 含 list/total/pageNo/pageSize。list 每项字段：id/name/company/contact/message/sourcePage/status/notification(state,lastError,updatedAt)/createdAt/updatedAt；联系方式仅权限内读取，不进入审计正文。

## PUT /api/open/v1/leads/{id} · 预约线索更新详情

可用性：API Key 可调用（权限 `leads:write`）。

### 参数（Path）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| status | 是 | string | — | 跟进状态，不代表成交 |

### 请求示例

```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/leads/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"status":"NEW"}'
```

### 响应结构

data 返回线索记录，字段：id/name/company/contact/message/sourcePage/status/notification(state,lastError,updatedAt)/createdAt/updatedAt；联系方式仅权限内读取，不进入审计正文。

## POST /api/open/v1/leads/{id}/notify · 预约线索通知创建/执行

可用性：API Key 可调用（权限 `leads:write`）。

### 参数（Path）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| confirm | 是 | boolean | — | 确认将该线索信息外发到当前机器人 |
| configVersion | 是 | integer | — | leads/robot 返回当前版本 |

### 请求示例

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/leads/101/notify" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"confirm":true,"configVersion":1}'
```

### 响应结构

data 返回 queued=true，仅表示排队。发送约束（去重）：要求 confirm 及当前 configVersion；未通知/FAILED/CANCELLED 状态可人工确认发送；SENT/SENDING/QUEUED/UNCERTAIN 状态禁止重复通知。机器人配置停用或更换时，取消旧配置的待发通知。

## GET /api/open/v1/leads/robot · 机器人配置查询

可用性：API Key 可调用（权限 `leads:read`）。

### 参数

无。

### 请求示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/leads/robot" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构

data 返回 provider/enabled/version；未配置时为 null，不含地址与密钥。

## GET /api/open/v1/webhook/config · Webhook 配置查询

可用性：仅本站后台会话（Key 调用一律 403，提示用户登录官网后台手工操作）。

### 参数

无。

### 请求示例

仅登录官网后台操作，无 curl 示例。

### 响应结构

data 返回 provider/enabled/version/urlConfigured/secretConfigured；不返回地址或密钥密文，不在公开站点配置。只允许飞书、企业微信、钉钉官方 HTTPS 路径。

## PUT /api/open/v1/webhook/config · Webhook 配置更新

可用性：仅本站后台会话（Key 调用一律 403，提示用户登录官网后台手工操作）。

### 参数（Body，application/json）

| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| provider | 是 | string | — | 唯一机器人平台 |
| enabled | 是 | boolean | — | 启用后新预约向所选内部群发送个人信息，须明确确认 |
| url | 否 | string | — | 官方HTTPS Webhook地址，首次或换平台必填；留空保留，不回显 |
| secret | 否 | string | — | 飞书/钉钉可选签名密钥，不回显；更换地址须重填 |
| clearSecret | 否 | boolean | false | 明确清除保存的签名密钥 |
| version | 是 | integer | — | 读取版本，首次0 |

### 请求示例

仅登录官网后台操作，无 curl 示例。

### 响应结构

data 返回 provider/enabled/version/urlConfigured/secretConfigured；不返回地址或密钥密文，不在公开站点配置。只允许飞书、企业微信、钉钉官方 HTTPS 路径。
