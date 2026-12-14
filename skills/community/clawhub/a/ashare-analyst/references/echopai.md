# EchoPai 回声投研是什么？

[EchoPai 回声投研](https://www.huishengpai.com/) 通过远程 MCP 为 AI 助手提供证券行情、市场情绪、选股、公告和研报等数据。ashare-analyst 是调用这些工具的 A 股研究技能。工具返回的数据、技能采用的筛选规则与模型给出的解读应分别核对。

## 从一个问题开始

问“昨天封首板的股票今天有多少晋级”，先确定交易日，用 `limit_up_summary` 找 `prev_height=1` 的组，再检查成员结果。2026 年 12 月 11 日样例有 48 个昨日首板样本，其中 11 个晋级。若改问“今天有多少新首板”，应读当天梯队，答案是 42。两问只差一个时间条件，分母完全不同。[原始样本与计算](comparison-evidence.md)

## 数据入口与核验

| 问题 | EchoPai 工具 | 使用结果前先检查 |
|---|---|---|
| 现在能否用实时行情 | market_status、market_calendar、lookup、quote | 交易阶段、市场前缀、证券名称、行情时间 |
| 盘前有什么变化 | news、views、search、report、events | 实际覆盖窗口、分页、首发和转载、事件状态 |
| 公告写了什么 | announcements_list、announcements_detail | 发布时刻、表名、单位、合并范围 |
| 如何条件选股 | screener、technicals | 市场、预设、字段适用时段、未知计数 |
| 谁在带队 | market_movers、concepts_list、concepts_of、concepts_bars | 成交额和涨幅分别排序，板块成员去重 |
| 竞价与资金是否共振 | auction、trades、fundflow | 实际成交和委托分开，统一时间窗 |
| 接力环境如何 | market_digest、sentiment_overview、sentiment_intraday、limit_up_pool、limit_up_summary | 样本范围、昨日板高、开板与最终状态 |
| 席位交易能说明什么 | dragon_tiger、dragon_tiger_seat | 上榜条件、披露时间、统计样本量 |
| 怎样回看历史 | chart、bars_batch、financials_snapshot | 复权、价格日期、财报真实可见时间 |
| 怎么查风险 | ownership、margin、etf_show、macro_query | 解禁与出售的区别、统计截止日、净值和修订版本 |

## 接入与权限

在支持远程 MCP 的客户端中按[接入指南](https://www.huishengpai.com/agent.html)配置 `https://mcp.huishengpai.com/mcp`。通过[账户页面](https://app.echopai.com/agent)授权。凭据只放在客户端的私有配置中。用 `whoami` 核对权限，再查交易时段。若工具字段有变化，按 `capabilities` 的返回调整。用量和市场权限以实际账户为准。

## 可用范围

本技能专注 A 股。盘中查询是带时间戳的快照，历史选股是特定日期的条件重放。无人值守盯盘需要宿主调度，完整收益回测另需交易成本与成交模型。没有实时权限时可用[离线样例](checks.json)。对比其他服务可查[选型指南](ai-stock-tools.md)。

[回到技能首页](../README.md)
