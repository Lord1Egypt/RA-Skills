# 访问统计与总览 — 旺小美官网

访问统计用于查询官网前台/后台的流量数据：总览聚合（含 90 天趋势）、请求明细、会话列表与会话事件、异常/疑似扫描聚合，均为只读查询，权限 `analytics:read`。站点总览（`/api/open/v1/overview`）是本站内容与线索的库快照，权限 `overview:read`。时间筛选均为上海时区自然日（YYYY-MM-DD），默认近 7 天；所有接口复用后台业务约束与目标校验，不接受操作者字段。

## 接口一览
| 能力 | 方法 | 路径 | 权限 | 可用性 |
|---|---|---|---|---|
| 异常/疑似扫描聚合 | GET | /api/open/v1/analytics/anomalies | analytics:read | Key 可调用 |
| 访问总览聚合（含趋势） | GET | /api/open/v1/analytics/overview | analytics:read | Key 可调用 |
| 请求明细列表 | GET | /api/open/v1/analytics/requests | analytics:read | Key 可调用 |
| 会话事件详情 | GET | /api/open/v1/analytics/sessions/{id} | analytics:read | Key 可调用 |
| 会话列表 | GET | /api/open/v1/analytics/sessions | analytics:read | Key 可调用 |
| 站点总览快照 | GET | /api/open/v1/overview | overview:read | Key 可调用 |

## GET /api/open/v1/analytics/anomalies · 异常/疑似扫描聚合

可用性：API Key 可调用（权限 `analytics:read`）。

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| country | 否 | string | — | 会话开始时国家精确值；__unknown__为无历史快照 |
| region | 否 | string | — | 省份/区域精确值；__unknown__为未知 |
| city | 否 | string | — | 城市精确值；__unknown__为未知 |
| device | 否 | string | — | 会话设备，仅行为/会话生效 |
| browser | 否 | string | — | 会话浏览器，仅行为/会话生效 |
| returning | 否 | string | — | 首次/再次会话，仅行为/会话生效 |
| audience | 否 | string | — | public仅前台/admin仅后台；不传包含前后台 |
| start | 否 | string | — | 开始自然日，上海时区YYYY-MM-DD，默认近7天 |
| end | 否 | string | — | 结束自然日，上海时区YYYY-MM-DD |
| path | 否 | string | — | 脱敏路径包含匹配 |
| userId | 否 | integer | — | 后台账号ID |
| visitorId | 否 | string | — | 匿名访客UUID |
| source | 否 | string | — | 首来源域名，仅会话/行为统计生效 |
| ip | 否 | string | — | 完整IPv4/IPv6来源地址，精确匹配 |
| exactPath | 否 | string | — | 已脱敏请求路径精确匹配，最多500字符 |
| anomaly | 否 | string | — | 异常/疑似扫描筛选；scan含非错误响应，非攻击成功证明 |
| category | 否 | string | — | page/api/admin/resource/analytics/health |
| statusCode | 否 | integer | — | 100至599，接口返回statusCodes供选择 |
| method | 否 | string | — | HTTP方法GET/POST/PUT/PATCH/DELETE/HEAD/OPTIONS/CONNECT/TRACE |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/analytics/anomalies?start=2026-12-16&end=2026-12-22" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
聚合对象（非分页列表）：
- `metrics`：total, errors, notFound, denied, limited, serverErrors, scan
- `statuses`：(label, count)
- `paths`：(path, count, firstSeen, lastSeen)
- `ips`：(ip, ipSource, count, firstSeen, lastSeen)
- 以及 start / end / anomaly / generatedAt / note

### 注意
- 默认排行 4xx/5xx；scan 按已脱敏路径启发式命中且包含 2xx。
- 卡片共用当前条件总请求分母；所选 anomaly 仅改变排行；状态/路径/IP 筛选同时作用；分类可重叠。
- 区间累计不是每秒速率；排行各取前 20；未采集 IP 独立保留。
- 仅覆盖应用记录；疑似扫描不等于漏洞存在或入侵成功，不自动封禁。

## GET /api/open/v1/analytics/overview · 访问总览聚合

可用性：API Key 可调用（权限 `analytics:read`）。

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| country | 否 | string | — | 会话开始时国家精确值；__unknown__为无历史快照 |
| region | 否 | string | — | 省份/区域精确值；__unknown__为未知 |
| city | 否 | string | — | 城市精确值；__unknown__为未知 |
| device | 否 | string | — | 会话设备，仅行为/会话生效 |
| browser | 否 | string | — | 会话浏览器，仅行为/会话生效 |
| returning | 否 | string | — | 首次/再次会话，仅行为/会话生效 |
| audience | 否 | string | — | public仅前台/admin仅后台；不传包含前后台 |
| start | 否 | string | — | 开始自然日，上海时区YYYY-MM-DD，默认近7天 |
| end | 否 | string | — | 结束自然日，上海时区YYYY-MM-DD |
| path | 否 | string | — | 脱敏路径包含匹配 |
| userId | 否 | integer | — | 后台账号ID |
| visitorId | 否 | string | — | 匿名访客UUID |
| source | 否 | string | — | 首来源域名，仅会话/行为统计生效 |
| pageNo | 否 | integer | 1 | 90天趋势窗口页码，不是排行列表分页 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/analytics/overview?start=2026-12-16&end=2026-12-22" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
聚合对象，不是分页列表：
- `enabled` / `startedAt` / `start` / `end` / `generatedAt`
- `metrics`：pv, uv, sessions, requests, submissions
- `engagement`：consultClicks, formStarts, activeMs, scrollMilestones
- `daily`：(day, pv, uv, sessions)
- 排行：pages / sources / devices / browsers / regions / visitors(label, count)
- 趋势窗口：`trendPage`、`trendWindow`(start, end, page, totalPages)

### 注意
- `pageNo` 控制 90 天趋势窗口页，不裁剪 pages 排行。
- 成功 health 不采集，期间 UV 不累加每日 UV。

## GET /api/open/v1/analytics/requests · 请求明细列表

可用性：API Key 可调用（权限 `analytics:read`）。

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |
| country | 否 | string | — | 会话开始时国家精确值；__unknown__为无历史快照 |
| region | 否 | string | — | 省份/区域精确值；__unknown__为未知 |
| city | 否 | string | — | 城市精确值；__unknown__为未知 |
| device | 否 | string | — | 会话设备，仅行为/会话生效 |
| browser | 否 | string | — | 会话浏览器，仅行为/会话生效 |
| returning | 否 | string | — | 首次/再次会话，仅行为/会话生效 |
| audience | 否 | string | — | public仅前台/admin仅后台；不传包含前后台 |
| start | 否 | string | — | 开始自然日，上海时区YYYY-MM-DD，默认近7天 |
| end | 否 | string | — | 结束自然日，上海时区YYYY-MM-DD |
| path | 否 | string | — | 脱敏路径包含匹配 |
| userId | 否 | integer | — | 后台账号ID |
| visitorId | 否 | string | — | 匿名访客UUID |
| source | 否 | string | — | 首来源域名，仅会话/行为统计生效 |
| ip | 否 | string | — | 完整IPv4/IPv6来源地址，精确匹配 |
| exactPath | 否 | string | — | 已脱敏请求路径精确匹配，最多500字符 |
| anomaly | 否 | string | — | 异常/疑似扫描筛选；scan含非错误响应，非攻击成功证明 |
| category | 否 | string | — | page/api/admin/resource/analytics/health |
| statusCode | 否 | integer | — | 100至599，接口返回statusCodes供选择 |
| method | 否 | string | — | HTTP方法GET/POST/PUT/PATCH/DELETE/HEAD/OPTIONS/CONNECT/TRACE |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/analytics/requests?pageNo=1&pageSize=25&start=2026-12-16&end=2026-12-22" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
分页列表（list / total / pageNo / pageSize）。list 每项：
id / receivedAt / method / path / scanReason（疑似扫描规则说明或 null，不是攻击结论）/ category / statusCode / durationMs / ip / ipSource / userAgent / os / browserVersion / language / country / region / city / isp / geoSource / user(id, email) / visitorId；`statusCodes` 为其他筛选下实际状态码（供进一步筛选）。

### 注意
- 区域优先保留已存值；缺失且有公网 IP 时在查询时用本地免费 ip2region IPv4/IPv6 库补充显示，不改写历史、不外传 IP；geoSource 为 offline:ip2region-版本。
- 仅网络出口归属地，不是精确位置；无 IP/内网/未命中仍未知，IP 可能为代理。

## GET /api/open/v1/analytics/sessions/{id} · 会话事件详情

可用性：API Key 可调用（权限 `analytics:read`）。

### 参数（Path）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| id | 是 | string | — | 目标标识；内容/人员为正整数，Key/会话为UUID（本接口为会话UUID） |

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |
| country | 否 | string | — | 会话开始时国家精确值；__unknown__为无历史快照 |
| region | 否 | string | — | 省份/区域精确值；__unknown__为未知 |
| city | 否 | string | — | 城市精确值；__unknown__为未知 |
| device | 否 | string | — | 会话设备，仅行为/会话生效 |
| browser | 否 | string | — | 会话浏览器，仅行为/会话生效 |
| returning | 否 | string | — | 首次/再次会话，仅行为/会话生效 |
| audience | 否 | string | — | public仅前台/admin仅后台；不传包含前后台 |
| start | 否 | string | — | 开始自然日，上海时区YYYY-MM-DD，默认近7天 |
| end | 否 | string | — | 结束自然日，上海时区YYYY-MM-DD |
| path | 否 | string | — | 脱敏路径包含匹配 |
| userId | 否 | integer | — | 后台账号ID |
| visitorId | 否 | string | — | 匿名访客UUID |
| source | 否 | string | — | 首来源域名，仅会话/行为统计生效 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/analytics/sessions/00000000-0000-4000-8000-000000000001?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
分页列表（list / total / pageNo / pageSize）。`session` 为会话字段；`list` 为事件，每项：
id / type / receivedAt / path / pageViewId / documentId / sequence / cta / activeMs / scrollDepth。

### 注意
- `activeMs` 是可见活跃估计，不等于精准停留。

## GET /api/open/v1/analytics/sessions · 会话列表

可用性：API Key 可调用（权限 `analytics:read`）。

### 参数（Query）
| 名称 | 必选 | 类型 | 默认 | 描述 |
|---|---|---|---|---|
| pageNo | 否 | integer | 1 | 页码从1开始 |
| pageSize | 否 | integer | 25 | 每页1至100；人员/SEO/重定向/友情链接固定20 |
| country | 否 | string | — | 会话开始时国家精确值；__unknown__为无历史快照 |
| region | 否 | string | — | 省份/区域精确值；__unknown__为未知 |
| city | 否 | string | — | 城市精确值；__unknown__为未知 |
| device | 否 | string | — | 会话设备，仅行为/会话生效 |
| browser | 否 | string | — | 会话浏览器，仅行为/会话生效 |
| returning | 否 | string | — | 首次/再次会话，仅行为/会话生效 |
| audience | 否 | string | — | public仅前台/admin仅后台；不传包含前后台 |
| start | 否 | string | — | 开始自然日，上海时区YYYY-MM-DD，默认近7天 |
| end | 否 | string | — | 结束自然日，上海时区YYYY-MM-DD |
| path | 否 | string | — | 脱敏路径包含匹配 |
| userId | 否 | integer | — | 后台账号ID |
| visitorId | 否 | string | — | 匿名访客UUID |
| source | 否 | string | — | 首来源域名，仅会话/行为统计生效 |

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/analytics/sessions?pageNo=1&pageSize=25" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
分页列表（list / total / pageNo / pageSize）。list 每项：
id / visitorId / user / country / region / city（会话开始快照，历史可空）/ startedAt / lastSeenAt / entryPath / source / device / browser / returning / utmSource / utmMedium / utmCampaign / _count.events。

## GET /api/open/v1/overview · 站点总览快照

可用性：API Key 可调用（权限 `overview:read`）。

### 参数
无。

### 请求示例
```bash
curl -sS "https://www.wangxiaomei.cn/api/open/v1/overview" \
  -H "Authorization: Bearer $WXM_OPEN_API_KEY"
```

### 响应结构
- `metrics`：pendingLeads, recentLeads, visibleContent, draftContent
- 以及 content / leads / recent / generatedAt / recentWindowStart / origin / warnings

### 注意
- 仅本站库快照。
