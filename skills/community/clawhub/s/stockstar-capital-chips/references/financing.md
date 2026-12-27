# 融资融券模块参考（financing）

## 1. URL 矩阵

三个维度：类型（汇总 `summary` / 明细 `detail`）× 市场（`all` 总计、`sh`、`sz`、`bj` 北交所）× 周期（`1d`、`3d`、`5d`、`10d`）。

| 命令 | URL 规则 |
|---|---|
| `summary all 1d` | `/Financing/` |
| `summary {sh|sz|bj} 1d` | `/Financing/{market}` |
| `summary all {period}` | `/Financing/all/{period}` |
| `summary {market} {period}` | `/Financing/{market}/{period}` |
| `detail all 1d net` | `/Financing/details` |
| `detail all 1d rqye` | `/Financing/details/all/rqye` |
| `detail all {period} net` | `/Financing/details/all/{period}` |
| `detail all {period} rqye` | `/Financing/details/all/{period}/rqye` |
| `detail {market} 1d net` | `/Financing/details/{market}` |
| `detail {market} 1d rqye` | `/Financing/details/{market}/rqye` |
| `detail {market} {period} net` | `/Financing/details/{market}/{period}` |
| `detail {market} {period} rqye` | `/Financing/details/{market}/{period}/rqye` |
| `stock {code} 1d` | `https://stock.quote.stockstar.com/info/financing_{code}.shtml` |
| `stock {code} {period}` | `.../info/financing_{code}_{period}.shtml` |
| `trend {market}` | `GET https://quote.stockstar.com/quoteapi/financing_chart/{0|1|2}/{YYYYMMDD}/{fre}`（0=总计、1=沪、2=深，`fre=1`） |

- 趋势接口从 `startDate` 起到最新交易日，最多约 1 年（实测 20240101 起返回约 246 个点，起点 20251219）；北交所（market=3）返回 `ret=-1`。
- 所有页面头部 `rzrq_nav_meta` 标注“数据日期：YYYY-MM-DD”；标题 `h1` 含市场与周期，如“2026-12-24 全市场融资融券交易总量（3日）”。

## 2. 表格结构

| 页面 | 表头特征 | 数据行（去掉 2 行表头后） |
|---|---|---|
| 1 日汇总 | 首行含“市场” | 4 行：沪市、深市、北交所、总计；13 列 |
| 多日汇总 | 首行含“交易日期” | 约 20 行时间序列（倒序）；11 列 |
| 明细（Top20） | 首行含“代码” | 20 行；13 列（代码、简称、交易日期 + 10 个数值） |
| 个股历史 | 首行含“交易日期” | 20 行；13 列（日期 + 12 个数值） |

KPI 卡片：`div.rzrq_kpi_item`（多日汇总、明细、个股页）；1 日汇总页没有卡片，回退解析图表上方 `div.hs_title p`（融资融券余额/融资余额/融资净买入/融券余额）。

## 3. 字段命名（各表通用）

| 字段 | 中文 | 单位 |
|---|---|---|
| `financing_balance` | 融资余额 | 元 |
| `financing_balance_ratio` | 融资余额占流通市值比 | % |
| `financing_buy` / `financing_repay` / `financing_net_buy` | 融资买入额 / 偿还额 / 净买入 | 元 |
| `securities_lending_balance` | 融券余额 | 元 |
| `securities_lending_volume` | 融券余量 | 股 |
| `securities_lending_sell` / `securities_lending_repay` / `securities_lending_net_sell` | 融券卖出量 / 偿还量 / 净卖出 | 股 |
| `margin_total_balance` | 融资融券余额 | 元 |
| `margin_balance_diff` | 融资融券余额差值 | 元 |
| `raw` | 页面原始展示文本（如“11466亿”“-3.31亿”“2.02%”“--”） | — |

- 页面数值按“亿/万”四舍五入展示，换算为元/股后为**近似值**（如“11466亿”→ `1146600000000.0`）；`--` → `null`。
- 多日汇总中 `financing_buy` 等为 **N 日累计**口径（表头为“3日买入额”等）；`financing_balance`、`securities_lending_volume` 为当日值。
- 趋势接口字段：`{tradedate, rzye(元), rqyl(股)}` → 输出 `{date, financing_balance, securities_lending_volume}`，为精确值。

## 4. 命令要点

```bash
python scripts/cli.py financing summary --market all --period 1d --json
python scripts/cli.py financing summary --market sh --period 3d --json
python scripts/cli.py financing detail --market all --period 10d --sort rqye --limit 5 --json
python scripts/cli.py financing stock 601318 --period 1d --json
python scripts/cli.py financing trend --market all --days 60 --json
```

- `detail` 只有前 20 名：`note` 为页面提示（如“按融资净买入额降序展示前 20 名；顶部卡片为全市场汇总”），`sort_label` 为“融资净买入”或“融券余额”。
- `stock` 的 `summary` 为本地计算：`trading_days, latest_date, oldest_date, financing_balance_change, financing_net_buy_sum, financing_balance_max/min`。
- `trend` 返回 `latest, change{financing_balance, financing_balance_pct, securities_lending_volume, securities_lending_volume_pct}, stats{...max/min}, series[]`；`days` 超过 250 会被截断并在 `notes` 说明。
- 明细与个股页的 `kpi` 固定为 `融资余额 / 融资净买入 / 融券余额 / 融资融券余额` 四项，每项 `{value, display}`。

## 5. 限制

- 页面不支持按历史日期查询（只能看最新交易日）。
- 明细只有 Top20，无法按“占流通市值比”排序或获取全市场完整排名。
- 北交所没有趋势接口；`trend` 传入 `bj` 返回 `failed`。
- 个股页最多展示最近 20 个交易日。
