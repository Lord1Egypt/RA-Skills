# 配额、重查询限流、结果截断与自检

## 普通配额
- 每个 API Key 独立 `rpm` 与 `day_cap`；响应头 `X-RateLimit-Limit/Remaining/Reset/Day-Limit/Day-Remaining`；
- `X-RateLimit-Reset` 为距当前分钟窗口重置的秒数，不是 Unix 时间戳；
- 4xx、304、权限失败、工具错误不计费（会退还预留）；成功请求才扣减；SSE ticket 计一次。

## 重查询独立限流（heavy tier）
- 场景包 `/v1/packs/*`、`/v1/minutes`、`/v1/dataset/daily|eod`、SSE ticket/直连 SSE，以及大 limit/大时间窗查询（`query_market>100`、`news>100` 或 `hours>168`、`bars>240`、`day>200`、`lhb>100`、`events>200`、`calendar>200` 或 `days>30` 等）同时消耗普通配额与重查询额度；
- 响应头 `X-Heavy-RateLimit-*`；超限返回 429 `heavy_rate_limited` + `Retry-After`；
- 当前额度/剩余/有效工具/可用端点：`GET https://guhang123.com/v1/me/usage`（MCP `get_my_usage`），返回 `limits`、`quota`、`heavy_quota`、`entitlements`（`allowed_tools`/`blocked_tools`/`allowed_endpoints`）。

## 结果截断与翻页
- 列表端点返回 `limit`/`offset`/`has_more`；事件/新闻部分支持 `next_before_id` 稳定游标；分钟线返回 `total`/`has_more`/`truncated_note`；
- 场景包 `has_more`/`has_more_note` 标明 Top-N 截断；`events` 单页最多 200 条；内容检索 `/v1/search` `limit<=50`/`offset<=100`（>20 消耗重查询额度）；
- 截断时按提示翻页/缩小 date/code/时间窗；不要假设默认页即全量；
- 超过单次上限返回 400 + hint，不会静默截断。

## 连接自检与升级
- `GET https://guhang123.com/v1/meta/selfcheck`（MCP `get_selfcheck`）：数据库、语义层、definitions、最新 day_state、权限与有效工具、版本、升级链接；
- Skill 安装：`guhang skill install --dir ~/.agents/skills/guhang --server https://guhang123.com --token $GUHANG_TOKEN`；
- Skill 下载：`https://guhang123.com/downloads/guhang-skill-0.9.0.zip`；变更日志：`https://guhang123.com/CHANGELOG.md`。
