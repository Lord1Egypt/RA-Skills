# 龙虎榜模块参考（billboard）

## 1. 页面与接口

| 用途 | URL |
|---|---|
| 最新榜单 | `https://quote.stockstar.com/BillBoard/{market}.htm`（`market` ∈ `sh`、`sz`、`bjs`；`/BillBoard/` 默认沪市） |
| 指定日期榜单 | `https://quote.stockstar.com/BillBoard/{market}_{YYYY-MM-DD}.html` |
| 席位明细接口 | `GET https://quote.stockstar.com/quoteapi/billboard_department/{tid}`（JSON，需带 `Referer: https://quote.stockstar.com/BillBoard/`） |
| 个股龙虎榜历史 | `https://stock.quote.stockstar.com/info/billboard_{code}.shtml`，第 N 页 `.../billboard_{code}_{N}.shtml` |
| 营业部档案页 | `https://quote.stockstar.com/BillBoard/department_{orgCode}_1_1_1.html`（暂未纳入命令） |

- 非交易日返回 200 的空态页（如 `sh_2026-12-20.html`，约 17KB，提示“暂无 2026-12-20 的沪市龙虎榜数据”），解析结果 `items=[]`，服务层返回 `failed`。
- 最新页标题不含日期，日期从明细面板的 `data-active-tid` 前 8 位（`YYYYMMDD`）推导。

## 2. 页面结构要点

- 摘要（页面发布值）：`#lhbSummaryStockCount / RecordCount / TotalAmount / TotalNet / BuyCount / SellCount`。合计净买入用 `&#x2B;` 表示正号，解析前需 HTML 反转义。
- 筛选是前端 JS，不改变服务端 HTML：`--reason`、`--net`、`--keyword`、`--sort` 都由本 Skill 在本地完成。
- 每只股票一行 `tr.lhb-stock-row`，属性：`data-stock-code / stock-name / amount / net-buy / volume / record-count / buy-records / sell-records / rids`。
- 行内 `td.col-ratio` 为净买占比；`button.lhb-reason-tag` 含 `data-reason-filter`（原因 id）与 `data-reason-label`（原因名称）。
- 明细行 `tr.lhb-detail-row` 内嵌席位表，**含嵌套 `</tbody>`**，不能用 tbody 边界截取；按 `<tr class="lhb-stock-row"` 切分。
- `tid` 规则：`{YYYYMMDD}{6位代码}{原因id补4位}`（如 `202612246031220007`）。多原因股票在明细面板有多个 `button.lhb-reason-tab`（各带 `data-tid`）；单原因只有 `data-active-tid`。解析时优先取 Tab，缺失时按规则推导。

## 3. 席位接口

响应：

```json
{"ret":0,"msg":"","data":{"databuy":[{"rank":1,"orgCode":"467861d6977a8d00","orgName":"沪股通专用","buyAmount":8424.38,"buyAmountPct":5.08,"sellAmount":0,"sellAmountPct":0,"tradeDate":20261224}],"datasell":[...]}}
```

- `databuy` / `datasell` 各为买入/卖出金额最大的前五名；金额单位万元，占比为占当日成交金额比例（%）。
- 归一化字段：`rank, org_name, org_code, amount, ratio, trade_date`（`buy` 取 `buyAmount/buyAmountPct`，`sell` 取 `sellAmount/sellAmountPct`）。
- 机构专用识别：`org_code == "jgmmtj"` 或 `org_name` 含“机构专用”。

## 4. 字段说明

### items[]（billboard list）

| 字段 | 类型 | 说明 |
|---|---|---|
| `code` / `name` | string | 代码 / 简称 |
| `market` / `market_label` | string | `sh/sz/bjs` / 沪市/深市/北交所 |
| `amount` | float | 成交金额（万元） |
| `net_buy` | float | 净买入（万元），负数为净卖出 |
| `net_buy_ratio` | float | 净买占比（%） |
| `volume` | float | 成交数量（万股） |
| `record_count` | int | 上榜记录数（多原因时 > 1） |
| `buy_records` / `sell_records` | int | 净买入 / 净卖出记录数 |
| `reasons[]` | list | `{id, name, tid}` |

### summary

| 字段 | 说明 |
|---|---|
| `stock_count` | 上榜股票数（单市场页面发布值；all 为合并去重后的本地计算值） |
| `record_count` | 上榜记录数（同一股票多原因分别计入） |
| `total_amount` | 合计成交金额（万元） |
| `total_net_buy` | 合计净买入（万元） |
| `net_buy_records` / `net_sell_records` | 净买入 / 净卖出记录数 |
| `source` | `published`（页面发布）或 `computed`（本地汇总） |

## 5. 示例

```bash
python scripts/cli.py billboard list --market sh --date 2026-12-24 --net buy --sort net --limit 3 --json
python scripts/cli.py billboard detail 603122 --date 2026-12-24 --json
python scripts/cli.py billboard history 600376 --with-seats --limit 5 --json
```

`detail` 返回片段：

```json
{
  "date": "2026-12-24", "market": "sh", "market_label": "沪市",
  "stock": {"code": "603122", "name": "合富中国", "amount": 157270.96, "net_buy": 10945.38, "net_buy_ratio": 6.96, "volume": 14377.3, "record_count": 2},
  "reasons": [
    {"id": "7", "name": "连续三个交易日内,涨幅偏离值累计达20%的证券", "tid": "202612246031220007", "status": "ok",
     "seats": {"buy": [{"rank": 1, "org_name": "沪股通专用", "org_code": "467861d6977a8d00", "amount": 4431.83, "ratio": 3.67, "trade_date": "2026-12-24"}], "sell": []},
     "institution": {"buy": false, "sell": false}}
  ]
}
```

## 6. 限制与待验证

- 营业部档案页（`department_{orgCode}_1_1_1.html`）的 URL 后三位参数未验证，暂未提供命令（规划中）。
- `history` 默认抓取全部页，最多 20 页（`BILLBOARD_MAX_HISTORY_PAGES`）。
- 同一天三市场合并的摘要、排序均为本地计算；`markets` 中保留各市场页面发布摘要。
