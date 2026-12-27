# 邮箱管理 — 旺小美官网

站点邮箱（SMTP/IMAP）的配置查询、连接测试、增量收信与发信。配置读取、增量收信、发信与收发记录查询可由 API Key 调用；邮箱配置修改（PUT config）与连接测试（test）仅限后台管理员浏览器会话，Key 调用一律 403（code 403，msg「此能力仅允许后台管理员会话」），应提示用户登录官网后台手工操作。收发信围绕单一「唯一发件邮箱」，并依赖当前邮箱配置版本号 `version` 防错发。

## 接口一览
| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 查询邮箱配置 | GET | /api/open/v1/mail/config | mail:read | Key 可调用 |
| 更新邮箱配置 | PUT | /api/open/v1/mail/config | 仅浏览器会话ADMIN；Key调用拒绝 | 仅后台会话 |
| SMTP/IMAP 连接测试 | POST | /api/open/v1/mail/test | 仅浏览器会话ADMIN；Key调用拒绝 | 仅后台会话 |
| 增量收取邮件 | POST | /api/open/v1/mail/sync | mail:read | Key 可调用 |
| 发送邮件 | POST | /api/open/v1/mail/send | mail:write | Key 可调用 |
| 收发记录列表 | GET | /api/open/v1/mail/messages | mail:read | Key 可调用 |
| 邮件详情 | GET | /api/open/v1/mail/messages/{id} | mail:read | Key 可调用 |

## GET /api/open/v1/mail/config · 查询邮箱配置

可用性：API Key 可调用（权限 `mail:read`）。

### 参数
无。

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/mail/config" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
邮箱名 / email / enabled / version；仅会话 ADMIN 返回服务器参数及授权码已配置标志，不返回授权码/密文。

### 注意
- PUT 及 test 仅会话超管可用，Key 不可改邮箱配置。

## PUT /api/open/v1/mail/config · 更新邮箱配置

可用性：仅本站后台会话（Key 调用一律 403，提示用户登录官网后台以同站管理员会话手工操作）。

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| name | 是 | string | — | 发件人名称，最多120字符 |
| email | 是 | string | — | 唯一发件邮箱 |
| enabled | 是 | boolean | — | 是否启用收发及账号邮件 |
| version | 是 | integer | — | 读取到的配置版本，首次0 |
| smtpHost | 是 | string | — | 公网SMTP服务器 |
| smtpPort | 是 | integer | — | 465隐式TLS或587强制STARTTLS |
| smtpUser | 是 | string | — | SMTP用户名 |
| smtpPassword | 否 | string | — | 授权码，不回显；留空保留，换账号/服务器须重填 |
| imapHost | 是 | string | — | 公网IMAP服务器 |
| imapPort | 是 | integer | — | 993强制TLS |
| imapUser | 是 | string | — | IMAP用户名 |
| imapPassword | 否 | string | — | 授权码，不回显；留空保留，换账号/服务器须重填 |

### 请求示例
```bash
curl -sS -X PUT "https://www.wangxiaomei.cn/api/open/v1/mail/config" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"name":"合成站点","email":"example@example.invalid","enabled":false,"version":1,"smtpHost":"smtp.example.invalid","smtpPort":465,"smtpUser":"example@example.invalid","imapHost":"imap.example.invalid","imapPort":993,"imapUser":"example@example.invalid"}'
```

### 响应结构
邮箱名 / email / enabled / version；仅会话 ADMIN 返回服务器参数及授权码已配置标志，不返回授权码/密文。

## POST /api/open/v1/mail/test · SMTP/IMAP 连接测试

可用性：仅本站后台会话（Key 调用一律 403，提示用户登录官网后台以同站管理员会话手工操作）。

### 参数
无。

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/mail/test" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
SMTP/IMAP 认证连接结果，不发信。

## POST /api/open/v1/mail/sync · 增量收取邮件

可用性：API Key 可调用（权限 `mail:read`）。

### 参数
无。

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/mail/sync" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
added / more。

### 注意
- 以 IMAP UID 增量收取，每次至多 100 封邮件，原件保留。
- 原文摘要唯一键去重；失败不推进游标，可再次收取。

## POST /api/open/v1/mail/send · 发送邮件

可用性：API Key 可调用（权限 `mail:write`）。

### 参数（Body，application/json）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| to | 是 | string | — | 单个收件邮箱 |
| subject | 是 | string | — | 主题1至500字符，不含换行 |
| text | 是 | string | — | 纯文本正文1至100000字符 |
| version | 是 | integer | — | 当前邮箱配置版本，防止错发 |
| submissionId | 是 | string | — | 本次写信UUID；相同值重复提交只返回原任务 |
| replyId | 否 | integer | — | 回复时原收件箱邮件ID；只允许当前邮箱 |

### 请求示例
```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/mail/send" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"to":"recipient@example.invalid","subject":"合成邮件主题","text":"合成邮件正文，不用于真实发送","version":1,"submissionId":"00000000-0000-4000-8000-000000000001"}'
```

### 响应结构
id / queued / state。

### 注意
- 仅排队，不代表送达。
- 按 submissionId 去重；worker 只提交一次，SMTP 结果不明为 UNCERTAIN 不自动重发。

## GET /api/open/v1/mail/messages · 收发记录列表

可用性：API Key 可调用（权限 `mail:read`）。

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | — | 页码从1开始，固定每页20；空邮箱同样返回20 |
| pageSize | 否 | integer | 20 | 此接口固定每页20；传入其他合法值不改变实际分页 |
| folder | 否 | string | — | inbox或sent，默认inbox |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/mail/messages?pageNo=1&folder=inbox" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
分页字段 items / count / page，固定 20 条。

### 注意
- 仅当前邮箱身份的本站收发记录；不读取 secretBody 或设密链接。
- 已发送为本站发信记录，不导入其他客户端已发送目录。

## GET /api/open/v1/mail/messages/{id} · 邮件详情

可用性：API Key 可调用（权限 `mail:read`）。

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | string/integer | — | 目标标识；内容/人员为正整数，Key/会话为UUID |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/mail/messages/101" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
安全正文、收发件人、主题、时间、状态、附件名称/大小。

### 注意
- 安全链接不回显；HTML 禁脚本/外部图片。
- 附件及大于 2MiB 邮件请在原邮箱查看。
