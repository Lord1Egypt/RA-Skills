---
name: wxm-website
slug: wxm-website
displayName: 旺小美官网
summary: 通过 curl 管理旺小美官网内容、线索、访问统计、SEO、邮箱与微信发布任务，覆盖 85 项接口。
description: 旺小美官网（wangxiaomei.cn）开放平台 API。管理官网内容（新闻/产品/企业页面/客户案例）、预约线索、访问统计、GEO/SEO 与重定向、友情链接、邮箱管理、微信发布任务、人员与 API Key、站点设置。用户提到旺小美官网、官网新闻/产品/案例/页面、官网内容发布、预约线索、官网流量、官网 SEO、微信发布任务时使用。旺小美医美业务数据（客户/盘客/接诊/录音）用 wxm-assistant，不适用本技能。
version: 1.0.0
---

# 旺小美官网 — 开放平台 API

直接用 curl 调用旺小美官网开放平台接口，覆盖官网内容管理、线索运营、流量分析和站点配置。**不使用任何脚本，所有调用都是 curl 命令。**

根据用户意图先读对应参考文件，再调用接口；不要凭猜测拼接口。

| 能力 | 用户示例 | 详细说明 |
|------|----------|----------|
| 官网新闻/新闻分类 | "发一条官网新闻" "看看官网新闻列表" | `content-news.md` |
| 官网产品/产品分类 | "上架一个新产品" "产品列表" | `content-pages.md` |
| 企业页面/客户案例 | "改一下关于我们页面" "客户案例有哪些" | `content-pages.md` |
| 内容预览/图片上传 | "预览一下这篇草稿" "传张封面图" | `content-news.md` |
| 访问统计/总览 | "官网最近流量怎么样" "异常请求有哪些" | `analytics.md` |
| 预约线索/webhook | "看看预约线索" "标记线索已联系" | `leads-webhook.md` |
| GEO/SEO/重定向/友情链接 | "查下 sitemap" "加个友链" | `seo-links.md` |
| 邮箱管理 | "官网邮箱收件记录" "同步邮箱" | `mail.md` |
| 人员/API Key/站点设置/操作日志 | "加个后台人员" "建一个 API Key" "最近改了什么" | `users-keys.md` |
| 微信发布任务 | "把这篇新闻发到公众号" "微信任务状态" | `wechat.md` |

---

## 接口调用规范

### 统一入口

```
https://www.wangxiaomei.cn/api/open/v1/<资源>
```

### 鉴权

- Header：`Authorization: Bearer $WXM_OPEN_API_KEY`
- `WXM_OPEN_API_KEY` 从环境变量获取。若未设置，提示用户：登录旺小美官网后台 → 开放平台 → 管理API Key → 创建（勾选所需模块 read/write 权限），然后 `export WXM_OPEN_API_KEY=<key>`
- 禁止把 Key 放进 URL/query/客户端代码，不把真实 Key 写入任何文件或日志

### 统一响应信封

```json
{"code":"0","msg":"success","data":{},"requestId":"服务端UUID"}
```

- `code` 是字符串：成功 `"0"`，失败对应 HTTP 状态；**必须同时检查 HTTP 状态码和 code**
- 业务数据在 `data` 里；列表返回 `list/total/pageNo/pageSize`

### 分页

- `pageNo` 从 1 开始；`pageSize` 范围 1–100，默认 25
- 例外（固定 pageSize 20，以响应为准）：`users`、`redirects`、`friend-links`、`seo`、`mail/messages`

### 限流与重试

- 每个 Key 每分钟最多 120 请求，跨实例共享
- 429 或超时：查询类可退避重试 1 次；**写操作不自动重试**，超时先查询目标是否已创建（或凭 requestId 查操作日志）再决定，创建类接口与微信发布严禁盲重发

### 仅后台会话的接口（Key 调用一律 403，不要用 curl 尝试）

共 5 项，提示用户登录官网后台手工操作：API Key 明文查看、webhook 配置查询/更新、邮箱配置更新、邮箱连接测试。

---

## 调用示例

```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/posts?pageNo=1&pageSize=20" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

写操作示例（JSON）：

```bash
curl -sS -X POST "https://www.wangxiaomei.cn/api/open/v1/categories" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"公司动态"}'
```

图片上传用 multipart，其余写操作全部 JSON。

---

## 工作守则

1. **默认只查询**。新增/更新/删除/发布/发送属于写操作，必须有用户明确指令；删除前先回读目标确认，再执行。
2. 按参考文件里的参数表传参，不编造字段；响应里的 `null`、`--`、缺失不等于 0。
3. 结果先用中文摘要回答，需要时再附关键原始字段；列表要说明分页状态，只有完整翻页后才称"全部"。
4. 操作日志的操作人是 Key 当时名称，不代表真实持有人身份。
5. 涉及图片：先调上传接口拿 URL，再用 URL 引用（见 `content-news.md` 图片上传）。
6. 外部任务（邮箱同步、微信发布）出现 PENDING/UNKNOWN 不等于成功或失败，用查询接口确认。
