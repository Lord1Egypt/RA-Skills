# 错误码与自愈

| code | HTTP | 触发 | 自愈 hint |
|---|---|---|---|
| `unauthorized` | 401 | 缺少/无效/过期/被吊销的 API Key | 请求头加 Authorization: Bearer <ghk_...>；检查 key 是否被 revoke 或过期 |
| `invalid_ticket` | 401 | SSE ticket 已使用/过期/与 path+query 不匹配/伪造 | 重新 POST /v1/stream/ticket（60 秒一次性，绑定 path+query） |
| `forbidden_scope` | 403 | key 的 scopes 不包含该接口/工具所需权限 | 查看错误 hint 中缺失的 scope（read:l1/market/news/f10/meta）；找管理员申请或换用有权限的 key |
| `rate_limited` | 429 | 超过 rpm 或日配额 | 读取 Retry-After 秒后再试；降低 limit / 减少并发 / 申请更高档位配额 |
| `heavy_rate_limited` | 429 | 超过重查询独立限流（场景包 / 分钟线归档 / 大结果导出 / 大 limit / 大时间窗 / SSE） | 读取 Retry-After 与 X-Heavy-RateLimit-* 头；降低 limit/时间窗、缩小查询范围或稍后重试 |
| `bad_date` | 400 | date 不是 8 位 YYYYMMDD | 改为 YYYYMMDD，例如 20261218（不要带横线） |
| `bad_symbol` | 400 | 代码格式无法识别 | 股票示例 600519 / 600519.SH / sh600519；行业指数示例 871060.CI |
| `bad_request` | 400 | 参数缺失/格式非法/超范围（表名/枚举/limit/days/offset 等） | 按 hint 修正参数；表名只允许 [a-z0-9_]；越界参数不再静默截断而是返回 400 |
| `not_found` | 404 | 表不存在 / 该日期无数据（可能非交易日或尚未聚合） | 调用 /v1/meta/freshness 查看 trade_date 与最新数据日期；非交易日换最近交易日 |
| `method_not_allowed` | 405 | 路径不支持该 HTTP 方法 | 数据端点均为 GET（仅 /v1/stream/ticket 为 POST） |
| `unsupported_media_type` | 415 | POST /v1/stream/ticket 或 POST /mcp 携带的 Content-Type 非 application/json（缺省 Content-Type 时按 application/json 处理） | 发送 header Content-Type: application/json |
| `payload_too_large` | 413 | 请求体超过 2MB 上限（统一返回错误信封） | 减小 JSON body；/mcp 超过 2MB 返回 JSON-RPC 413 |
| `query_timeout` | 504 | query_market 查询超过 5s statement_timeout | 缩小 date/code 范围、降低 limit，或改用 /v1/day|/v1/quote|/v1/limit 等专用端点 |
| `internal_error` | 500 | 平台内部异常（会带 request_id） | 稍后重试并保留 request_id 反馈给管理员；先查 /v1/status |
