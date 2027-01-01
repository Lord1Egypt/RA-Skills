# API Contract

Flight Scout exposes two transports:

- REST API: default base URL `https://www.flightscout.fly`
- Streamable HTTP MCP: endpoint `https://www.flightscout.fly/mcp` (helper: `scripts/mcp_call.py`)

## Keyless MCP trial vs API key

- Keyless MCP trial works immediately without an API key. It supports `search_flights`, `search_fare_calendar`, `explore_destinations`, `search_hidden_city_flights` (shared-IP daily allowance; cached hits cost 0 units), and `search_airports` (always free, 0 units). Anonymous `search_hidden_city_flights` defaults to and caps `max_destinations` at 5 candidate cities; a free API key unlocks up to 10 (`Plus 15`, `Pro 20`).
- When `FLIGHT_SCOUT_API_KEY` is empty or a placeholder, `scripts/call_api.py` automatically routes `search`, `calendar`, `explore`, `airport-search`, and `hidden-city-sync` to the keyless MCP trial and returns `meta.transport = "mcp_keyless_trial"` with `meta.tool`.
- REST-only commands (`hidden-city-job-create`, `job-status`, `usage`) require a real API key; without one they return structured error `api_key_required` pointing to `https://www.flightscout.fly/register`.
- When a real `FLIGHT_SCOUT_API_KEY` is configured, `scripts/call_api.py` uses the REST API (`X-API-Key` header), and `scripts/mcp_call.py` sends the same key as `X-API-Key` to `/mcp`.
- `scripts/call_api.py` maps CLI commands to MCP tools: `search` → `search_flights`, `calendar` → `search_fare_calendar`, `explore` → `explore_destinations`, `airport-search` → `search_airports`, `hidden-city-sync` → `search_hidden_city_flights`.
- Lowercase `origin` / `destination` / `focus_city` / `currency` / `market` codes are normalized to uppercase before sending.

Common response envelope (both transports):

```json
{
  "request_id": "uuid",
  "data": {},
  "meta": {},
  "error": null
}
```

MCP session lifecycle (`scripts/mcp_call.py`):

1. `POST /mcp` `initialize` — captures `Mcp-Session-Id` and negotiated `MCP-Protocol-Version`.
2. `POST /mcp` `notifications/initialized`.
3. `POST /mcp` `tools/call` (or `tools/list` with `--list-tools`).
4. `DELETE /mcp` with `Mcp-Session-Id` to clean up the session (best-effort, 5s timeout).

The MCP helper supports gzip responses, JSON or SSE (`data:` lines) responses, at most one retry on transient network errors / `IncompleteRead` / HTTP 502, 503, 504, and never retries 4xx errors.

## REST configuration

基础配置：

- Base URL: 默认 `https://www.flightscout.fly`
- Header: `X-API-Key`
- 可选 Header: `Idempotency-Key`
- 常见额度响应头：
  - `X-Flight-Scout-Plan-Code`
  - `X-Flight-Scout-Quota-Status`
  - `X-Flight-Scout-Quota-Used-Units`
  - `X-Flight-Scout-Quota-Remaining-Units`
  - `X-Flight-Scout-Quota-Window-End`

## POST /v1/flights/search

普通查询和同步甩尾查询支持 `limit`（CLI 用 `--limit`），整数 1–50，默认每个列表 10 条。
默认按价格升序，显式指定的普通航班排序优先。筛选在截取之前执行，`limit` 不改变扫描范围。
结果数据共用 48 KiB 预算，MCP 按转义后的文本计算。甩尾候选优先于对照航班。
`truncated=true` 表示只返回了部分完整记录，`available_counts` 列出被截取的列表在截取前的条数。
`result_status=no_matching_offers` 表示未找到符合条件的普通航班。遇到错误请记录 `request_id`。

请求体：

```json
{
  "origin": "LHR",
  "destination": "PEK",
  "date": "2026-05-01",
  "return_date": null,
  "passengers": 1,
  "cabin_class": "economy",
  "max_polls": 3,
  "sort_by": "best",
  "locale": "zh-CN",
  "with_booking_summary": false,
  "booking_summary_limit": 0
}
```

- 响应里的 `data.offers` 会按 `sort_by` 排序，但不会只返回前几条
- `booking_summary_limit` 只限制附加订票摘要数量，不会截断主报价列表
- `max_polls` 默认 3：3 次已能拿全直飞参考价与候选集合；调到 4 不会增加候选，只会多花约 10 秒（实测 15s → 25s）。调到 1–2 经常拿不到直飞参考价，`selection_mode` 会退化成 `one_stop_fallback`。

## POST /v1/flights/calendar

请求体：

```json
{
  "origin": "PVG",
  "destination": "CDG",
  "date_start": "2026-07-03",
  "date_end": "2026-07-15",
  "passengers": 1,
  "cabin_class": "economy",
  "locale": "zh-HK",
  "currency": "CNY",
  "window_days": 30,
  "max_pages": 3,
  "timeout": 12
}
```

## POST /v1/flights/explore

目的地灵感（"任意目的地"/最低价探索）查询。请求体示例：

```json
{
  "origin": "JFK",
  "date": "2027-06-15",
  "return_date": null,
  "focus_city": null,
  "theme": null,
  "scope": "all",
  "max_price": null,
  "currency": "USD",
  "limit": 15
}
```

- `theme` 可选：`NATURAL_SCENERY` / `ARCHITECTURE_HUMANITIES` / `SIGHTSEEING_ROUTE` / `SANDY_BEACH` / `LIFE_LEISURE`
- `scope` 可选：`all` / `intl` / `domestic`
- `limit` 范围 `1..100`（CLI 默认 `15`，API 默认 `30`）

## POST /v1/flights/hidden-city/search

轻量同步查询。该端点会使用平台默认策略，并会强制限制：

- 服务端会返回当前扫描范围内的全部候选，不接受 `max_candidates`
- `max_destinations` 控制同步扫描要探索的延伸目的地数量：匿名 MCP 试用默认且最多 `5` 个候选目的地；免费 API Key 解锁最多 `10` 个（Plus 15、Pro 20）
- 支持 `with_booking_summary`（默认 `false`）与 `booking_summary_limit`（默认 `0`）

常见判断方式：

- 如果响应里的 `data.hidden_city_count > 0`，代表快速查询已经发现隐藏城市候选
- 如果 `data.hidden_city_count == 0`，只代表“快速查询暂未发现”，不等于完整异步查询也一定没有结果
- 读取 `data.direct_reference.selection_mode`、`direct_available`、`one_stop_available`、`stops` 来判断参考价是否真的是直飞；如果 `selection_mode` 为 `one_stop_fallback`，就要明确告诉用户“目标航线没有直飞，只找到了 1 次中转参考价”

## POST /v1/flights/hidden-city/jobs

完整异步查询（需要 API Key）。返回：

```json
{
  "request_id": "uuid",
  "data": {
    "job_id": "uuid",
    "status": "queued",
    "status_url": "/v1/jobs/uuid"
  },
  "meta": {
    "queued": true
  },
  "error": null
}
```

## GET /v1/jobs/{job_id}

返回 `queued` / `running` / `succeeded` / `failed` / `expired` 之一。

- 当状态为 `succeeded` 时，结果通常位于 `data.result`

## GET /v1/airports/search

查询参数：

- `q`
- `locale`

## GET /v1/account/usage

支持查询参数：

- `period=all`
- `period=day`
- `period=month`

返回结果中的 `data.quota` 会给出当前额度周期摘要，常用字段包括：

- `used_units`
- `remaining_units`
- `window_started_at`
- `window_ends_at`
- `status`

`period` 只影响聚合统计窗口，不影响 `quota` 当前周期摘要。

## Common quota_exceeded error

当当前请求会超出 Free / Personal 套餐的包含额度时，接口会返回 `402 quota_exceeded`。

- `error.code = quota_exceeded`
- `meta.used_units` / `meta.included_units` / `meta.remaining_units` 用于表示当前周期额度状态
- `meta.request_units` / `meta.projected_units` 用于表示这次请求为什么会被拦截
- `meta.cycle_started_at` / `meta.cycle_ends_at` 用于表示本周期时间范围
- 同一批关键信息也会通过 `X-Flight-Scout-Quota-*` 响应头返回，方便脚本或网关直接读取
