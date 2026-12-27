# 标准配方

索引：`GET https://guhang123.com/v1/recipes/index.json`；单条完整代码/坑/断言：`GET https://guhang123.com/v1/recipes/{id}`。

| id | 标题 | 意图 | scope |
|---|---|---|---|
| `limitup-ladder` | 涨停/连板梯队复盘 | 取某交易日涨停列表、连板梯队、炸板池，用于复盘当日市场情绪 | `read:l1 + read:market` |
| `intraday-pankou` | 分时与盘口（3 秒快照近似） | 取某股当日分时成交额/均价、实时盘口、市场分时累计成交额对比 | `read:l1` |
| `market-review` | 每日复盘一页 | 快速得到某交易日市场概况：涨跌家数、封板/跌停、成交额、封单榜、指数 | `read:l1 + read:market + read:news` |
| `lhb` | 龙虎榜与机构席位 | 查询某日龙虎榜明细、营业部与机构席位、净买额统计 | `read:market` |
| `capital_flow` | 资金流向与两融 | 查主力资金流排名、北向资金、两融余额 | `read:market` |
| `theme-hot` | 题材涨停分布、成分与排行 | 查当日风口题材、题材成分股与强度、热股人气 | `read:market` |
| `f10-fin` | F10 与财报取数 | 看某公司主营/概念/财务摘要，以及结构化财务指标（防未来函数） | `read:f10 + read:market` |
| `backtest-bars` | 回测标准取数（复权/停牌/涨跌停） | 为回测取干净的日线+复权因子+涨跌停价+交易日历+停牌 | `read:market` |
| `news-sentiment` | 新闻/快讯检索与公告 | 按时间/来源/关键词取快讯、公告，统计热度 | `read:news + read:market` |
| `calendar-unlock` | 投资日历/解禁日历 | 查未来 N 天宏观事件、IPO、限售解禁 | `read:news` |
| `daily-review-pack` | 每日复盘（场景包一次拿全） | 一条调用拿到每日复盘全部上下文（市场/涨停梯队/题材/龙虎榜/资金流/日历），带质量门与可复现 snapshot_id | `read:market + read:l1 + read:news` |
| `lhb-seat-profile` | 龙虎榜营业部与机构席位统计 | 按席位名称关键字统计近 N 天上榜次数、净买入、偏好个股与最近操作 | `read:market` |
| `eod-backtest-pack` | 回测 EOD 标准数据包 | 按交易日下载标准化截面 zip：后复权价、涨跌停价、估值、ST 标记，免去自行 join 与复权 | `read:market` |
| `market-radar-stream` | 全市场盘中雷达（事件流 + 聚合流，替代 3 秒轮询） | 不逐个拉 5000 只行情，用 SSE 事件流拿封板/开板/回封/急拉，再用市场聚合流与按需报价补齐 | `read:l1 + read:news` |
