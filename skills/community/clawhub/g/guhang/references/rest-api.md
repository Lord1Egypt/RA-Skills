# REST / MCP 接入

- 服务地址：`https://guhang123.com`
- 认证：`Authorization: Bearer ghk_...`；每个 key 独立 scopes/rpm/日配额/重查询额度。
- 统一错误体：`{error, code, hint, status, request_id, doc_url}`；按 `hint` 自愈，不要循环重试同一个 4xx。
- 仍有问题/数据错误/缺能力：带 `request_id` 调 MCP `submit_feedback` 或 `POST {base}/v1/feedback`（勿含密钥）。
- 机器清单：`https://guhang123.com/v1/manifest`；OpenAPI：`https://guhang123.com/v1/openapi.json`；Swagger：`https://guhang123.com/v1/docs`。
- MCP：Streamable HTTP `POST /mcp`（需 `Authorization` 与 `Accept: application/json, text/event-stream`；先 `initialize` 取 `Mcp-Session-Id`，再 `tools/list`/`tools/call`）。

## MCP 客户端配置
```json
{"mcpServers":{"guhang":{"type":"streamable-http","url":"https://guhang123.com/mcp","headers":{"Authorization":"Bearer ghk_..."}}}}
```

## REST 端点（均需 Bearer；scope 见列）

| Method | Path | Scope | 说明 |
|---|---|---|---|
| GET | `/v1/quote` | `read:l1` | 实时最新快照（≤50 个代码，含封板标记；核心宽基指数如 000001.SH 读 l1.index_snapshot） |
| GET | `/v1/bars` | `read:l1` | L1 分钟 bar（symbol 必填；mins=1/5/15/30/60/120，limit≤500 默认 60 取最近 N 根、无 offset；默认含 09:25 真实竞价 bar，排除 09:15-09:24/09:26-09:29 虚拟价，include_auction=true 含全部；历史 1/5min 可回退 /v1/minutes） |
| GET | `/v1/day` | `read:l1` | 每日个股状态（sealed_up/sealed_dn/high/low/amount；/v1/daily 为别名） |
| GET | `/v1/daily` | `read:l1` | 每日个股状态别名（等同 /v1/day） |
| GET | `/v1/market` | `read:l1` | 当日市场概览（涨跌家数/成交额 + indices 核心宽基实时快照，闭市回退日线） |
| GET | `/v1/rank` | `read:l1` | 榜单：seal 封单榜 / press 跌停封单 / amount 成交额榜 |
| GET | `/v1/query/market` | `read:market` | 通用查询 market.* 表（table, date, code, limit≤200, offset≤50000） |
| GET | `/v1/hot` | `read:market` | 热榜最新快照 |
| GET | `/v1/news` | `read:news` | 新闻/快讯/公告（hours/source/keyword/limit≤200/offset；min_importance=0..10、order=time|importance、按标题跨来源去重） |
| GET | `/v1/news/sources` | `read:news` | 新闻源健康状态 |
| GET | `/v1/calendar` | `read:news` | 投资日历（days≤90, limit≤500） |
| GET | `/v1/f10/{code}` | `read:f10` | F10 文本（profile/company/finance/operate，max_chars≤20000） |
| GET | `/v1/task-routes` | `public` | 任务路由表：按需求选场景包/工具/端点（goal 关键词过滤；无状态公开） |
| GET | `/v1/meta/catalog` | `read:market|l1|news` | 表清单（含中文名/说明；schema=market|l1|news） |
| GET | `/v1/meta/search` | `any` | 元数据搜索（先搜后查）：跨表/字段/口径返回候选，再 describe_table/query_market |
| GET | `/v1/search` | `read:news|read:market|read:f10` | 内容混合检索（新闻/公告/研报/F10/archive）：关键词+向量RRF，支持 sources/date_from/date_to/code 过滤；向量不可用自动降级 lexical |
| GET | `/v1/content/announcement` | `read:market` | 公告 PDF 抽取全文（url 或 doc_id；status=ok|empty|failed；未抓取 404+hint） |
| GET | `/v1/content/research` | `read:market` | 研报 PDF 抽取全文（url 或 doc_id；status=ok|empty|failed；未抓取 404+hint） |
| GET | `/v1/meta/selfcheck` | `any` | 连接自检：服务/数据库/语义层/权限/有效工具/重查询额度/版本与升级链接 |
| GET | `/v1/meta/table/{name}` | `read:market|l1|news` | 表结构 + 语义口径 + 3 行样例（agent 必先调用） |
| GET | `/v1/meta/definitions` | `read:*` | 平台口径定义（代码/日期/单位/复权/涨跌停/采样边界等） |
| GET | `/v1/meta/freshness` | `read:meta` | 数据新鲜度总览（判断数据是否可用） |
| GET | `/v1/meta/sync` | `read:meta` | 历史数据 同步状态 |
| GET | `/v1/meta/quality` | `read:meta` | 数据质量自检（12 项：sync_errors/l1_snapshot_fresh/core_tables_complete/limit_list_latest/news_recency/l1_agg_fresh/intraday_events/registry_coverage/auction_snapshot_today/minutes_coverage/news_source_stale/deliver_webhook_backlog；status=ok|warn|fail） |
| GET | `/v1/meta/lineage` | `read:meta` | 数据血缘（关键表来源/采集方式/更新频率） |
| GET | `/v1/me/usage` | `any` | 我的配额与今日用量 |
| POST | `/v1/feedback` | `any` | 提交问题反馈/数据纠错/文档建议/功能需求（带 request_id/tool/category/message；勿含密钥） |
| GET | `/v1/status` | `public` | 平台公开状态 |
| GET | `/v1/limit` | `read:market` | 涨跌停复盘：涨停/炸板/跌停、连板梯队与分层、涨停原因 |
| GET | `/v1/lhb` | `read:market` | 龙虎榜：个股榜 + 机构/营业部明细 + 席位净买聚合 |
| GET | `/v1/auction` | `read:market` | 盘前集合竞价（market.auction_daily，按成交额排序） |
| GET | `/v1/auction/snapshot` | `read:l1` | 09:25 集合竞价首帧快照（l1.auction_snapshot 永久归档，无则回退 market.auction_daily+warnings） |
| GET | `/v1/theme` | `read:market` | 题材/板块涨幅前排 + 涨停家数最多的行业 |
| GET | `/v1/openwin` | `read:l1` | 开盘窗口涨跌家数/绿盘比例（09:45 后） |
| GET | `/v1/mkt-amt` | `read:l1` | 全市场分时累计成交额（亿元） |
| GET | `/v1/sector-amt` | `read:l1` | 行业分时累计成交额（行业分类2021 L1，元；按 hhmm 序列，支持 date/level=L1） |
| GET | `/v1/minutes` | `read:l1` | 历史分钟线（归档文件，每日收盘后自动追加；freq=1min|5min，date 可选，limit≤2000 默认 100；支持个股与特色指数 881/883/884/885/886，如 883957/883957.CI；返回 total/has_more/truncated_note；支持 ETag/304） |
| GET | `/v1/minutes/status` | `read:l1` | 分钟线历史覆盖情况（文件数/大小/日期范围索引） |
| GET | `/v1/dataset/index` | `read:market` | 可下载的 daily/eod 数据集日期索引（最新 N 个交易日） |
| GET | `/v1/dataset/daily` | `read:market` | 每日数据快照 zip（daily/valuation_daily/adjust_factors/limit_daily_stats 等 CSV，支持 ETag/304） |
| POST | `/v1/stream/ticket` | `read:l1|read:news` | SSE 一次性 ticket（60s，绑定 path+query；body {path,query}） |
| GET | `/v1/stream/quotes` | `read:l1` | SSE 实时行情（≤200 代码；snapshot→tick 增量；?ticket= 或 Bearer） |
| GET | `/v1/stream/full` | `read:l1` | SSE 全市场 3s 快照帧（单连接 ~5500 只，紧凑列数组；替代 3s 全市场轮询） |
| GET | `/v1/stream/market` | `read:l1` | SSE 市场概览（每 5 秒/帧变化推送） |
| GET | `/v1/stream/events` | `read:news+read:l1` | SSE 事件流（news/openwin/limit_seal/limit_open/limit_reseal/surge） |
| GET | `/v1/packs/review` | `read:market+read:l1+read:news` | 【场景包】每日复盘：市场+涨停梯队+题材+龙虎榜+资金流+日历，一次拿全 |
| GET | `/v1/packs/limit-ladder` | `read:market+read:l1` | 【场景包】连板梯队：分层/晋级率/昨日涨停溢价/涨停原因 |
| GET | `/v1/packs/stock/{code}` | `read:market+read:l1+read:f10+read:news` | 【场景包】个股一页纸：行情/估值/涨跌停价/概念/F10/财报/新闻 |
| GET | `/v1/packs/morning` | `read:market+read:l1+read:news` | 【场景包】盘前竞价数据摘要：昨日涨停股列表+竞价首帧+隔夜新闻+日历 |
| GET | `/v1/packs/theme` | `read:market` | 【场景包】题材统计：题材涨幅与涨停家数排行/成分股统计 |
| GET | `/v1/packs/sector` | `read:market+read:l1` | 【场景包】行业/概念统计：各行业涨跌/成交额/封板、题材排行与涨停家数统计 |
| GET | `/v1/packs/events` | `read:market` | 【场景包】公告/业绩预告/快报/分红/研报事件流（近 N 天） |
| GET | `/v1/lhb/seat` | `read:market` | 龙虎榜席位画像（近 N 天上榜/净买/偏好个股/最近明细） |
| GET | `/v1/events` | `read:l1` | 盘中事件历史（limit_seal/limit_open/limit_reseal/surge，保留3天；默认 limit=20，支持 offset/before_id，带 has_more 与 next_before_id） |
| GET | `/v1/dataset/eod` | `read:market` | 标准回测 EOD 数据包 zip（后复权价+涨跌停价+估值+ST标记） |
| GET | `/v1/snapshots/{id}` | `read:*` | 读取已存档的可复现场景包快照（按 snapshot_id 逐字节重放） |
| GET | `/v1/recipes/index.json` | `public` | 配方索引（14 条） |
| GET | `/v1/recipes/{rid}` | `public` | 单条配方详情（步骤/代码/坑/断言） |

## MCP 工具

| 工具 | Scope | 说明 |
|---|---|---|
| `catalog_tables` | `read:market` | 列出数据表（market/l1/news） |
| `describe_table` | `read:market` | 表结构+语义口径+样例 |
| `query_market` | `read:market` | 通用查询 market.* 表 |
| `get_quote` | `read:l1` | 实时最新快照 |
| `get_bars` | `read:l1` | L1 分钟 bar |
| `get_day_state` | `read:l1` | 每日个股状态 |
| `get_market` | `read:l1` | 当日市场概览 |
| `get_rank` | `read:l1` | 封单/压单/成交额榜 |
| `get_news` | `read:news` | 新闻/快讯 |
| `get_calendar` | `read:news` | 投资日历 |
| `get_f10` | `read:f10` | F10 文本 |
| `get_hot_rank` | `read:market` | 热榜 |
| `get_sync_status` | `read:meta` | 历史数据 同步状态 |
| `get_freshness` | `read:meta` | 数据新鲜度总览 |
| `get_agent_guide` | `any` | 平台接入指南（Markdown） |
| `get_task_routes` | `any` | 任务路由：按需求选场景包/工具/端点（goal 关键词过滤） |
| `search_meta` | `any` | 元数据搜索：按关键词找表/字段/口径（先搜后查） |
| `search_content` | `any` | 内容混合检索（新闻/公告/研报/F10/archive；关键词+向量RRF；hybrid 可降级 lexical） |
| `get_content_text` | `read:market` | 获取公告/研报 PDF 抽取全文（url 或 doc_id） |
| `get_my_usage` | `any` | 我的配额/今日用量/重查询额度/有效工具清单 |
| `get_selfcheck` | `any` | 连接自检：数据库/语义层/权限/版本/升级链接 |
| `get_definitions` | `any` | 平台口径定义列表 |
| `submit_feedback` | `any` | 提交问题反馈/数据纠错/文档建议/功能需求（带 request_id/tool/category/message） |
| `get_limit_stats` | `read:market` | 涨跌停/炸板/跌停/连板梯队/涨停原因 |
| `get_lhb` | `read:market` | 龙虎榜+机构营业部+席位聚合 |
| `get_auction` | `read:market` | 盘前集合竞价数据 |
| `get_auction_snapshot` | `read:l1` | 09:25 集合竞价首帧快照（l1 归档，回退 auction_daily） |
| `get_theme` | `read:market` | 题材/板块涨幅与涨停行业 |
| `get_openwin` | `read:l1` | 开盘窗口涨跌家数/绿盘比例 |
| `get_mkt_amt` | `read:l1` | 全市场分时成交额 |
| `get_sector_amt` | `read:l1` | 行业分时累计成交额（行业分类2021 L1，元） |
| `get_minutes` | `read:l1` | 历史 1min/5min 分钟线（默认 limit=100；支持个股与 881/883/884/885/886 特色指数，如 883957/883957.CI） |
| `get_data_quality` | `read:meta` | 数据质量自检 |
| `get_lineage` | `read:meta` | 数据血缘 |
| `get_daily_review` | `read:market+read:l1+read:news` | 【场景包】每日复盘一次拿全 |
| `get_limit_ladder` | `read:market+read:l1` | 【场景包】连板梯队/晋级率/溢价 |
| `get_stock_sheet` | `read:market+read:l1+read:f10+read:news` | 【场景包】个股一页纸 |
| `get_morning_brief` | `read:market+read:l1+read:news` | 【场景包】盘前竞价简报 |
| `get_theme_radar` | `read:market` | 【场景包】题材雷达 |
| `get_sector_pack` | `read:market+read:l1` | 【场景包】行业/概念强度 |
| `get_event_pack` | `read:market` | 【场景包】公告/研报/预告事件流 |
| `get_lhb_seat` | `read:market` | 龙虎榜席位画像 |
| `get_intraday_events` | `read:l1` | 盘中事件历史（封板/开板/回封/急拉；默认 limit=20，带 has_more） |

MCP Prompts：`daily-review` / `morning-brief` / `limitup-ladder` / `auction-review` / `backtest-data`；
Resources：`guhang://guide` / `guhang://definitions`。
