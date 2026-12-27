# 场景包（一次拿全上下文）

所有场景包返回统一信封：{pack, pack_version, date, as_of, freshness_s, quality_ok, completeness_ok?, warnings[], snapshot_id, snapshot_replayable, components[], data}；缺失数据为 null 并写入 warnings，不伪造。quality_ok=true 表示与包 scope 相关的平台质量自检无 fail；warn（如历史分钟归档缺口/盘中时效提示）仍保留在 warnings，不阻断当前包数据但请阅读；completeness_ok 表示该包内部各子块是否返回且日期一致（盘中常为 false，见 data.completeness.missing）。snapshot_id 是内容指纹：管理员存档后的快照可用 GET /v1/snapshots/{id} 回放（未存档返回 404，snapshot_replayable=false）。

| pack | REST 端点 | MCP 工具 | 参数 | 说明 |
|---|---|---|---|---|
| `review.daily` | `/v1/packs/review` | `get_daily_review` | date=YYYYMMDD(可选；默认今日，盘中 limits 用 l1 近似，盘后切换为日频口径) | 每日复盘完整上下文（市场/涨停/梯队/题材/龙虎榜/资金流/日历） |
| `limit.ladder` | `/v1/packs/limit-ladder` | `get_limit_ladder` | date=YYYYMMDD(可选), limit<=300 | 连板梯队/晋级率/昨日涨停溢价/涨停原因 |
| `stock.sheet` | `/v1/packs/stock/{code}` | `get_stock_sheet` | symbol=600519|600519.SH|sh600519（MCP 仅用 symbol；REST 路径参数为 code；不支持 date，date 为最新日线日、quote 为实时） | 个股一页纸 |
| `morning.brief` | `/v1/packs/morning` | `get_morning_brief` | - | 盘前竞价数据摘要（昨日涨停股列表/竞价/首帧快照/新闻/日历；不支持 date；响应字段 brief_mode=pre_open|intraday|after_close 表示调用时点） |
| `theme.radar` | `/v1/packs/theme` | `get_theme_radar` | date=YYYYMMDD(可选；默认最近可用交易日，题材日线通常盘后入库), limit<=100 | 题材统计（题材涨幅与涨停家数排行/成分股统计） |
| `lhb.seat` | `/v1/lhb/seat` | `get_lhb_seat` | seat=名称关键字(必填), days<=365 | 龙虎榜席位画像（近 N 天上榜/净买/偏好个股/最近明细） |
| `sector.strength` | `/v1/packs/sector` | `get_sector_pack` | date=YYYYMMDD(可选), limit<=100 | 行业/概念统计：行业涨跌/成交额/封板、题材排行与涨停家数统计 |
| `events.weekly` | `/v1/packs/events` | `get_event_pack` | date=YYYYMMDD(可选), days<=60, limit<=200 | 公告/预告/快报/分红/研报事件流 |

常见陷阱：
- 盘后数据入库有时间窗（如 limit_daily_stats 约 18:30-19:30）；盘中 review 的涨停口径用 l1.day_state 近似，并在 `warnings`/`date_note` 标注；
- `quality_ok=true` 表示与包 scope 相关的平台质量自检无 fail；`warnings` 仍可能含非阻断告警（历史分钟归档缺口、盘中口径、缺失子块说明等），必须阅读；
- `has_more=true` 表示列表被截断，按 `has_more_note` 缩小范围或下钻 `query_market`；不要假设默认页即全量；
- `snapshot_id` 为内容指纹；管理员存档后的快照可回放（`GET /v1/snapshots/{id}`），未存档返回 404。
