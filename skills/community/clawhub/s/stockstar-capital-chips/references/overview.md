# 联合视图参考（overview / stock）

## 1. 设计原则

- 一个包、三个隔离模块、两个联合视图；任一模块失败或无数据不拖垮整体。
- 只做事实汇总与并列展示，**不打分、不给结论**。
- 每个模块独立标注 `data_date` 与 `status`（`ok` / `empty` / `failed`）。
- 页面发布值与本地计算值分开标注（`source: published | computed`）。

## 2. overview（市场级资金面日报）

```bash
python scripts/cli.py overview --json
python scripts/cli.py overview --date 2026-12-23 --top 5 --json
```

并发抓取三个模块（`ThreadPoolExecutor`，P95 ≤ 5 秒）：

| 模块 | 调用 | 产出 |
|---|---|---|
| `billboard` | `billboard.service_list(market="all", date=date)` | `data_date, summary(computed), market_summaries{sh,sz,bjs 页面发布值}, top_net_buy[top], top_net_sell[5]` |
| `blocktrade` | `blocktrade.service_summary(date=date)` | `data_date, summary{total_count, total_amount, total_volume, premium, flat, discount, unknown, institution}, top_by_amount[5]` |
| `financing` | `financing.service_summary(market="all", period="1d")` | `data_date, kpi, markets[{market, financing_balance, financing_balance_ratio, financing_net_buy, financing_buy, financing_repay, securities_lending_balance, margin_total_balance}]` |

返回结构：

```json
{
  "status": "ok", "view": "overview", "date": "2026-12-24",
  "modules": {
    "billboard": {"status": "ok", "data_date": "2026-12-24", "summary": {"stock_count": 61, "record_count": 73, "total_amount": 7485823.67, "total_net_buy": -9456.24, "net_buy_records": 37, "net_sell_records": 36, "source": "computed"}, "top_net_buy": [...], "top_net_sell": [...]},
    "blocktrade": {"status": "ok", "data_date": "2026-12-24", "summary": {...}, "top_by_amount": [...]},
    "financing": {"status": "ok", "data_date": "2026-12-24", "kpi": {"融资余额": {"value": 2184500000000.0, "display": "21845亿"}, ...}, "markets": [...]}
  },
  "missing": [], "empty": [], "notes": ["..."]
}
```

规则：

- `missing`：抓取失败（`status="failed"`，含 `error`）；`empty`：该模块无数据（`status="empty"`，含 `message`）。
- 三个模块全部失败/无数据 → 返回 `failed`。
- 指定 `--date` 时，融资融券页面不支持按日查询，仍返回最新交易日数据，`notes` 会提示日期不一致，调用方必须转述。
- `top` 取值 1–30，默认 10；`top_net_sell` 固定最多 5 条。
- 合并摘要（`stock_count` 为三市场去重股票数，其余为累加）与排序是本地计算值。

## 3. stock（个股资金面档案）

```bash
python scripts/cli.py stock 600376 --json
python scripts/cli.py stock 首开股份 --with-seats --limit 3 --json
```

并发抓取三个**个股历史页**（不扫当日全量榜单，P95 ≤ 3 秒）：

| 模块 | 调用 | 产出 |
|---|---|---|
| `billboard` | `billboard.service_history(code, with_seats, limit)` | `total, count, items[{date, code, name, reason, tid, seats?, institution?, seat_status?}]` |
| `blocktrade` | `blocktrade.service_stock(code, page=1, limit=limit)` | `total, count, items[{date, price, volume, amount, buyer, seller}]`（不提供收盘价与折溢率） |
| `financing` | `financing.service_stock(code, period="1d")` | `data_date, kpi, summary(20 日汇总), latest, recent[limit]` |

规则：

- 无记录的模块标 `empty`（例如未上榜、无大宗交易、非两融标的）；抓取失败标 `failed` 并列入 `missing`。
- 三个模块均无记录或失败 → 返回 `failed`。
- 股票名称优先取模块页面上的简称；`--limit` 默认 5，须为正整数；`--with-seats` 仅影响龙虎榜模块（为每条记录请求一次席位接口）。
- 模块内 `note` 说明口径（如大宗交易个股页无折溢率、两融 summary 为计算值）。

## 4. 示例输出（文本模式）

```text
🧭 资金面日报 2026-12-24
【龙虎榜】数据日期 2026-12-24
  上榜 61 只 / 73 条，合计成交 7,485,823.67 万元，合计净买入 -9,456.24 万元
  净买入 东信和平(002017) +22,383.30 万元｜...
【大宗交易】数据日期 2026-12-24
  成交 138 笔，总成交额 169,064.99 万元；溢价 0 笔 / 平价 38 笔 / 折价 96 笔 / 折溢率缺失 4 笔；机构专用买入 42 笔、卖出 11 笔
【融资融券】数据日期 2026-12-24
  融资融券余额 22137亿｜融资余额 21845亿｜融资净买入 -7.39亿｜融券余额 291.91亿
```
