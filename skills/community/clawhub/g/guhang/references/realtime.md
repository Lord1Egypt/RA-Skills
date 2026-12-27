# 实时行情与 SSE

- 少量代码实时快照：`GET https://guhang123.com/v1/quote?symbols=600519,000001.SZ`（≤50 个；>20 个进入重查询额度，含 rise_speed）。
- 行业分时成交额：`GET https://guhang123.com/v1/sector-amt?date=YYYYMMDD&level=L1`（行业分类2021 一级行业累计成交额，元；重查询）。
- 全市场：`POST https://guhang123.com/v1/stream/ticket` 换取 60 秒一次性 ticket（绑定 path+query），或直接用 Bearer 连接：
  - `/v1/stream/full`：全市场 3 秒快照帧 `event: frame`（单连接约 5500 只，紧凑列数组 `code,price,pre_close,pct,amount,bid1,bid1_v,ask1,ask1_v,open,high,low,vol,rise_speed,name,up_limit,down_limit`；每 key 并发≤2，第 3 条 429）；
  - `/v1/stream/events?types=news,openwin,limit_seal,limit_open,limit_reseal,surge`：事件流（默认 types=news,openwin；盘中事件需显式传）；历史 3 天用 `/v1/events`；
  - `/v1/stream/market`：市场聚合每 5s 帧（底层 day_state 约 20s 刷新，看 `stale_s/data_ts`）；
  - `/v1/stream/quotes?symbols=...`：≤200 代码，snapshot→tick 增量。
- 连接：空闲 15s 心跳；`Last-Event-ID` 回放最近 24 条（10 分钟 TTL；full 无回放）；quotes/market/events 每 key≤5 并发；阻塞 30s 服务端断开慢消费者。
- ticket 一次性：失败/重连需重新 `POST /v1/stream/ticket`；原生 EventSource 会自动复用旧 URL，建议用 fetch/Bearer 或 Python/JS SDK 管理重连。
- 实时数据基于 3 秒快照，不是逐笔/L2；午休与盘后无新帧（仅心跳）。交易时段 09:15-15:05。
